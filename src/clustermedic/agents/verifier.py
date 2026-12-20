"""Verifier: re-reads the cited evidence, applies fixed rules, then asks a model to find fault."""

from __future__ import annotations

import re
from typing import Any

from clustermedic.agents.runtime import (
    Deps,
    StepUsage,
    ask,
    defang,
    render_evidence,
    render_findings,
    render_incident,
    text_hash,
)
from clustermedic.agents.specialists import TOOLS
from clustermedic.core.budget import AgentAllowance, BudgetExceeded
from clustermedic.gateway.client import Message
from clustermedic.schemas import (
    AgentName,
    Diagnosis,
    Evidence,
    EvidenceKind,
    Finding,
    ReadingDraft,
    Verdict,
    VerdictDraft,
)
from clustermedic.tools.toolbox import CallRecord, Toolbox, degraded_servers

_LOG_REF = re.compile(r"^log:(?P<file>.+)#L(?P<line>\d+)$")


async def refetch(toolbox: Toolbox, cited: list[Evidence]) -> tuple[list[str], list[str]]:
    """Read each cited item again. Returns (missing or changed, could not be checked)."""
    changed: list[str] = []
    unchecked: list[str] = []
    cache: dict[str, CallRecord] = {}
    for e in cited:
        match = _LOG_REF.match(e.ref)
        name, args = f"{e.server}.{e.tool}", e.args
        if match and e.server == "logs":
            line = int(match["line"])
            name, args = "logs.lines", {"file": match["file"], "start": line, "end": line}
        key = f"{name}{sorted(args.items())}"
        if key not in cache:
            try:
                cache[key] = await toolbox.call(name, args)
            except BudgetExceeded:
                unchecked.append(e.alias)
                continue
        record = cache[key]
        if degraded_servers([record]):
            unchecked.append(e.alias)
            continue
        found = {i.ref: text_hash(i.text) for i in (record.result.data.items if record.result.data else [])}
        # A live metric series gains points between reads, so only its presence is checked.
        if e.ref not in found or (e.kind is not EvidenceKind.METRIC and found[e.ref] != e.hash):
            changed.append(e.alias)
    return changed, unchecked


def check_rules(cited: list[Evidence], changed: list[str]) -> Verdict | None:
    """Reasons to reject that need no judgement."""
    labels = [e.alias for e in cited]
    reason = None
    if not cited:
        reason = "The diagnosis cites no valid evidence."
    elif all(label in changed for label in labels):
        reason = "None of the cited evidence could be found at its source."
    elif all(e.kind is EvidenceKind.DOC for e in cited):
        reason = "Only runbooks are cited. They describe what can happen, not what did."
    return Verdict(decision="reject", reason=reason, unsupported=labels, by="rules") if reason else None


async def verify(
    deps: Deps,
    diagnosis: Diagnosis,
    findings: list[Finding],
    evidence: dict[str, Evidence],
    usage: StepUsage,
) -> tuple[Verdict, list[CallRecord]]:
    by_id = {e.id: e for e in evidence.values()}
    cited = [by_id[i] for i in diagnosis.evidence_ids if i in by_id]
    toolbox = Toolbox(
        deps.transport,
        deps.scope,
        AgentAllowance(deps.budget),
        TOOLS[AgentName.SINGLE],
        deps.config.tool_timeout_s,
    )
    changed, unchecked = await refetch(toolbox, cited)
    ruled = check_rules(cited, changed)
    if ruled:
        return ruled, toolbox.records

    message = _review_request(deps, diagnosis, findings, evidence, cited, changed, unchecked)
    messages = [{"role": "user", "content": message}]
    draft = await ask(deps, "verifier", "verifier", messages, VerdictDraft, usage, may_use_reserve=True)
    disowned = [check.cite for check in draft.checks if not check.supports]
    unsupported = [c for c in dict.fromkeys([*changed, *disowned]) if c in evidence]
    decision: Any = draft.decision
    if decision == "accept" and all(e.alias in unsupported for e in cited):
        decision = "reject"  # accepting a cause while disowning all of its evidence is a contradiction
    supported = any(check.supports and check.cite in {e.alias for e in cited} for check in draft.checks)
    verdict = Verdict(
        decision=decision,
        reason=draft.reason,
        unsupported=unsupported,
        followups=draft.followups,
        nothing_against=supported and not any(c in evidence for c in draft.contradicted_by),
    )
    return verdict, toolbox.records


async def read_blind(
    deps: Deps, diagnosis: Diagnosis, evidence: dict[str, Evidence], usage: StepUsage
) -> str | None:
    """Ask for a category without saying which one was proposed. Returns the objection, if there is one."""
    cited = [e for e in evidence.values() if e.id in diagnosis.evidence_ids and e.kind is not EvidenceKind.DOC]
    lines = "\n".join(render_evidence(e) for e in cited)
    message = f'Evidence:\n<tool_output tool="evidence.fetch" untrusted="true">\n{lines}\n</tool_output>'
    messages: list[Message] = [{"role": "user", "content": message}]
    reading = await ask(deps, "verifier", "reader", messages, ReadingDraft, usage, may_use_reserve=True)
    if reading.category is diagnosis.category:
        return None
    return f"A reader who saw only the evidence chose {reading.category}: {reading.failure}"


def _review_request(
    deps: Deps,
    diagnosis: Diagnosis,
    findings: list[Finding],
    evidence: dict[str, Evidence],
    cited: list[Evidence],
    changed: list[str],
    unchecked: list[str],
) -> str:
    lines = "\n".join(render_evidence(e) for e in cited if e.alias not in changed)
    return "\n\n".join(
        [
            render_incident(deps.incident),
            f"Diagnosis under review: {diagnosis.category} (confidence {diagnosis.confidence:.2f})\n"
            f"Summary: {defang(diagnosis.summary)}\n"
            f"Causal chain: {defang(' -> '.join(diagnosis.causal_chain))}\n"
            f"Alternatives: {', '.join(a.category for a in diagnosis.alternatives) or 'none given'}",
            "Cited evidence, read again now:\n"
            f'<tool_output tool="evidence.fetch" untrusted="true">\n{lines}\n</tool_output>\n'
            f"No longer found: {', '.join(changed) or 'none'}. "
            f"Could not be read again: {', '.join(unchecked) or 'none'}.",
            "All findings:\n" + render_findings(findings, evidence),
            "Give your verdict.",
        ]
    )
