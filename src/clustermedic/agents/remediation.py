"""Remediation planner: maps an accepted diagnosis to allow-listed action proposals."""

from __future__ import annotations

from clustermedic.actions.catalog import catalogue_text, vet
from clustermedic.agents.runtime import Deps, StepUsage, ask, defang, render_evidence, render_incident
from clustermedic.schemas import ActionProposal, Diagnosis, Evidence, RemediationDraft


async def plan_remediation(
    deps: Deps, diagnosis: Diagnosis, evidence: dict[str, Evidence], usage: StepUsage
) -> tuple[list[ActionProposal], list[str]]:
    """Returns (proposals that passed policy, reasons others were blocked)."""
    wanted = set(diagnosis.evidence_ids)
    lines = "\n".join(render_evidence(e) for e in evidence.values() if e.id in wanted)
    message = "\n\n".join(
        [
            f"Action catalogue:\n{catalogue_text(deps.config.actions)}",
            render_incident(deps.incident),
            f"Accepted diagnosis: {diagnosis.category}\nSummary: {defang(diagnosis.summary)}",
            f'Evidence:\n<tool_output tool="evidence" untrusted="true">\n{lines}\n</tool_output>',
            "Propose actions.",
        ]
    )
    messages = [{"role": "user", "content": message}]
    draft = await ask(deps, "remediation", "remediation", messages, RemediationDraft, usage, may_use_reserve=True)
    return vet(draft.actions, deps.incident, deps.config.actions)
