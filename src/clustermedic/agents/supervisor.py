"""Supervisor: plans the investigation, then assembles the diagnosis. Has no tools."""

from __future__ import annotations

from clustermedic.agents.runtime import (
    Deps,
    StepUsage,
    ask,
    render_findings,
    render_incident,
    valid_cites,
)
from clustermedic.schemas import (
    Alternative,
    Assignment,
    Diagnosis,
    DiagnosisDraft,
    Evidence,
    Finding,
    Plan,
    PlanDraft,
    RootCause,
    SpecialistName,
)

DEGRADED_CONFIDENCE_CAP = 0.6
CORE: tuple[SpecialistName, ...] = ("log", "metrics", "config")
DEFAULT_QUESTIONS: dict[SpecialistName, str] = {
    "log": "What is the earliest real error, and which process or rank reported it?",
    "metrics": "Which GPU, host or server metrics changed before the failure, and what do they rule out?",
    "config": "Which launch argument, resource request, path or version could cause this failure?",
    "knowledge": "Which runbooks or past incidents match, and what tells similar causes apart?",
}


def default_plan(knowledge: bool) -> Plan:
    names: list[SpecialistName] = [*CORE, "knowledge"] if knowledge else [*CORE]
    return Plan(hypotheses=[], assignments=[Assignment(agent=n, question=DEFAULT_QUESTIONS[n]) for n in names])


async def make_plan(deps: Deps, usage: StepUsage) -> Plan:
    message = render_incident(deps.incident) + "\n\nPlan the investigation."
    draft = await ask(
        deps, "supervisor", "supervisor_plan", [{"role": "user", "content": message}], PlanDraft, usage
    )
    chosen = {a.agent: a for a in draft.assignments}
    if not deps.config.pipeline.knowledge:
        chosen.pop("knowledge", None)
    # One evidence source is never enough to verify a cause, so logs are always read and at least
    # two specialists run, whatever the model planned.
    for name in CORE:
        if name == "log" or len(chosen) < 2:
            chosen.setdefault(name, Assignment(agent=name, question=DEFAULT_QUESTIONS[name]))
    return Plan(hypotheses=list(dict.fromkeys(draft.hypotheses)), assignments=list(chosen.values()))


async def synthesize(
    deps: Deps,
    findings: list[Finding],
    evidence: dict[str, Evidence],
    degraded: list[str],
    rejections: list[str],
    usage: StepUsage,
) -> Diagnosis:
    parts = [render_incident(deps.incident), "Findings:\n" + render_findings(findings, evidence)]
    if degraded:
        parts.append(f"Unavailable sources: {', '.join(degraded)}")
    if rejections:
        parts.append("Earlier diagnoses were rejected because: " + " | ".join(rejections))
    parts.append("Give the diagnosis.")
    draft = await ask(
        deps,
        "synthesizer",
        "supervisor_synthesize",
        [{"role": "user", "content": "\n\n".join(parts)}],
        DiagnosisDraft,
        usage,
        may_use_reserve=True,
    )
    cites = valid_cites(draft.cites, evidence)
    summary, confidence = draft.summary, draft.confidence
    if degraded:
        confidence = min(confidence, DEGRADED_CONFIDENCE_CAP)
        summary += f" (Not checked, because unavailable: {', '.join(degraded)}.)"
    seen = {draft.category}
    alternatives: list[Alternative] = []
    for alternative in draft.alternatives:
        if alternative.category not in seen:
            seen.add(alternative.category)
            alternatives.append(alternative)
    return Diagnosis(
        category=draft.category,
        summary=summary,
        causal_chain=draft.causal_chain,
        evidence_ids=[evidence[c].id for c in cites],
        confidence=confidence,
        alternatives=alternatives,
        degraded_sources=degraded,
    )


def partial_diagnosis(findings: list[Finding], evidence: dict[str, Evidence], reason: str) -> Diagnosis:
    """Built without a model, for when there is no budget or no model left."""
    best = sorted(findings, key=lambda f: -f.confidence)[:3]
    claims = " ".join(f"[{f.agent}] {f.claim}" for f in best) or "No findings were collected."
    labels = dict.fromkeys(a for f in best for a in f.evidence)
    return Diagnosis(
        category=RootCause.UNKNOWN,
        summary=f"Incomplete investigation ({reason}). Strongest findings so far: {claims}",
        causal_chain=[],
        evidence_ids=[evidence[a].id for a in labels],
        confidence=0.0,
        alternatives=[],
        incomplete=True,
    )
