"""Shared agent machinery: structured model calls, evidence labelling and rendering."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from uuid import UUID, uuid5

from pydantic import BaseModel, ValidationError

from clustermedic.config import AppConfig, load_prompt
from clustermedic.core.budget import Budget
from clustermedic.gateway.client import Message, ModelGateway
from clustermedic.observability.logging import log
from clustermedic.schemas import AgentName, Draft, Evidence, Finding, FindingDraft, IncidentIn
from clustermedic.tools.toolbox import CallRecord, Scope, ToolTransport


class StepFailed(RuntimeError):
    """The model returned invalid output twice."""


class StepUsage(BaseModel):
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float | None = None
    energy_j: float | None = None


@dataclass
class Deps:
    """Everything an agent needs for one incident."""

    incident_id: UUID
    incident: IncidentIn
    config: AppConfig
    gateway: ModelGateway
    transport: ToolTransport
    budget: Budget

    @property
    def scope(self) -> Scope:
        i = self.incident
        return Scope(i.external_ref, i.node, i.namespace, i.pod, i.repo, i.repo_ref)


async def ask[T: Draft](
    deps: Deps,
    role: str,
    prompt: str,
    messages: list[Message],
    schema: type[T],
    usage: StepUsage,
    *,
    may_use_reserve: bool = False,
) -> T:
    """One structured model call. Invalid output is retried once with the validation error."""
    text = load_prompt(prompt, deps.config.prompts_version, deps.config.prompt_overrides)
    instructions = text + "\n" + schema.instructions()
    system: Message = {"role": "system", "content": instructions}
    conversation = [system, *messages]
    for attempt in range(2):
        deps.budget.take_llm_call(may_use_reserve=may_use_reserve)
        reply = await deps.gateway.complete(
            role,
            conversation,
            schema.__name__,
            schema.form(),
            group=str(deps.incident_id),
            timeout_s=deps.budget.remaining_s(),
        )
        deps.budget.add_llm_usage(
            reply.tokens_in, reply.tokens_out, reply.tokens_cached, reply.cost_usd, reply.fallback
        )
        usage.tokens_in += reply.tokens_in
        usage.tokens_out += reply.tokens_out
        if reply.cost_usd is not None:
            usage.cost_usd = (usage.cost_usd or 0.0) + reply.cost_usd
        if reply.energy_j is not None:
            usage.energy_j = (usage.energy_j or 0.0) + reply.energy_j
        try:
            return schema.model_validate_json(_strip_fence(reply.text))
        except ValidationError as exc:
            problem = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5])
            log.warning("invalid_model_output", role=role, attempt=attempt, problem=problem)
            conversation = [
                *conversation,
                {"role": "assistant", "content": reply.text[:4000]},
                {
                    "role": "user",
                    "content": f"That was not valid: {problem}. Reply again with corrected JSON only.",
                },
            ]
    raise StepFailed(f"{role} returned invalid output twice")


def _strip_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    return text


# ----------------------------------------------------------------------- evidence
ALIAS_PREFIX = {
    AgentName.LOG: "L",
    AgentName.METRICS: "M",
    AgentName.CONFIG: "C",
    AgentName.KNOWLEDGE: "K",
    AgentName.SINGLE: "S",
}


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


@dataclass
class EvidenceBook:
    """Gives every citable item a short label the model can cite, and resolves labels back.

    The excerpt always comes from the tool result, so a model cannot fabricate evidence: at worst
    it cites a label that does not exist, which is dropped. Labels are numbered per agent and
    round, so parallel agents produce the same prompts on every run and replay works.
    """

    incident_id: UUID
    agent: AgentName
    round: int = 0
    items: dict[str, Evidence] = field(default_factory=dict)
    _by_ref: dict[tuple[str, str], str] = field(default_factory=dict)
    invalid_cites: int = 0

    def add(self, record: CallRecord) -> list[Evidence]:
        out: list[Evidence] = []
        for item in record.result.data.items if record.result.data else []:
            digest = text_hash(item.text)
            alias = self._by_ref.get((item.ref, digest))
            if alias is None:
                alias = f"{ALIAS_PREFIX[self.agent]}{self.round * 1000 + len(self.items) + 1}"
                self._by_ref[(item.ref, digest)] = alias
                self.items[alias] = Evidence(
                    id=uuid5(self.incident_id, f"{item.ref}:{digest}"),
                    alias=alias,
                    kind=item.kind,
                    ref=item.ref,
                    excerpt=item.text,
                    hash=digest,
                    agent=self.agent,
                    server=record.server,
                    tool=record.tool,
                    args=record.args,
                )
            out.append(self.items[alias])
        return out

    def resolve(self, drafts: list[FindingDraft]) -> list[Finding]:
        findings: list[Finding] = []
        for draft in drafts:
            cites = valid_cites(draft.cites, self.items)
            self.invalid_cites += len(draft.cites) - len(cites)
            if cites:  # a claim without real evidence is not a finding
                findings.append(
                    Finding(agent=self.agent, claim=draft.claim, evidence=cites, confidence=draft.confidence)
                )
        return findings


def valid_cites(cites: list[str], known: dict[str, Evidence]) -> list[str]:
    cleaned = [c.strip().strip("[]") for c in cites]
    return [c for c in dict.fromkeys(cleaned) if c in known]


# ---------------------------------------------------------------------- rendering
def defang(text: str) -> str:
    """Keep untrusted text on one line and unable to close the tag that wraps it."""
    flat = text.replace("\r", " ").replace("\n", " / ")
    for tag in ("tool_output", "incident"):
        flat = flat.replace(f"<{tag}", f"({tag}").replace(f"</{tag}", f"(/{tag}")
    return flat


def render_evidence(evidence: Evidence) -> str:
    return f"[{evidence.alias}] {evidence.ref} | {defang(evidence.excerpt)}"


def render_tool_output(record: CallRecord, evidence: list[Evidence]) -> str:
    head = f'<tool_output tool="{record.server}.{record.tool}" untrusted="true">'
    if not record.result.ok:
        body = f"(error) {defang(record.result.error or 'unknown error')}"
    elif not evidence:
        body = "(no matching data)"
    else:
        body = "\n".join(render_evidence(e) for e in evidence)
        if record.result.data and record.result.data.truncated:
            body += f"\n(truncated; {record.result.data.more or 'narrow the query to see more'})"
    return f"{head}\n{body}\n</tool_output>"


def render_incident(incident: IncidentIn) -> str:
    fields = {
        "title": incident.title,
        "source": incident.source,
        "job_id": incident.external_ref,
        "severity": incident.severity,
        "node": incident.node,
        "namespace": incident.namespace,
        "pod": incident.pod,
        "repo": incident.repo,
        "repo_ref": incident.repo_ref,
        "started_at": incident.started_at,
        "ended_at": incident.ended_at,
    }
    lines = [f"{k}: {defang(str(v))}" for k, v in fields.items() if v is not None]
    return '<incident untrusted="true">\n' + "\n".join(lines) + "\n</incident>"


def render_findings(findings: list[Finding], evidence: dict[str, Evidence]) -> str:
    """Findings in a fixed order, each followed by the evidence it cites."""
    if not findings:
        return "(no findings)"
    order = list(AgentName)
    blocks = []
    for f in sorted(findings, key=lambda f: order.index(f.agent)):
        lines = "\n".join("  " + render_evidence(evidence[a]) for a in f.evidence)
        blocks.append(f"- {f.agent} (confidence {f.confidence:.2f}): {defang(f.claim)}\n{lines}")
    return '<tool_output tool="findings" untrusted="true">\n' + "\n".join(blocks) + "\n</tool_output>"
