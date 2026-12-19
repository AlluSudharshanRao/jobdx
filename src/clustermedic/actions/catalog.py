"""The allow-list. If an action or parameter is not defined here, it cannot be proposed or run."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from clustermedic.config import ActionPolicy
from clustermedic.schemas import ActionDraft, ActionProposal, IncidentIn

# Values end up in job scripts and API calls, so shell metacharacters are refused outright.
SafeStr = Annotated[str, Field(pattern=r"^[A-Za-z0-9_./@:+-]+$", max_length=300)]


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Overrides(Params):
    batch_size: int | None = Field(default=None, ge=1, le=100_000)
    gradient_accumulation_steps: int | None = Field(default=None, ge=1, le=10_000)
    max_seq_len: int | None = Field(default=None, ge=1, le=2_000_000)
    gradient_checkpointing: bool | None = None
    tensor_parallel_size: int | None = Field(default=None, ge=1, le=1024)
    gpus: int | None = Field(default=None, ge=1, le=1024)
    gpu_memory_utilization: float | None = Field(default=None, gt=0, le=0.98)
    max_num_seqs: int | None = Field(default=None, ge=1, le=10_000)
    max_model_len: int | None = Field(default=None, ge=1, le=2_000_000)
    num_workers: int | None = Field(default=None, ge=0, le=512)
    cpus_per_task: int | None = Field(default=None, ge=1, le=1024)
    shm_size_gb: int | None = Field(default=None, ge=1, le=2048)
    nccl_timeout_s: int | None = Field(default=None, ge=10, le=86_400)
    output_dir: SafeStr | None = None
    dataset_path: SafeStr | None = None
    tmpdir: SafeStr | None = None
    image: SafeStr | None = None
    exclude_node: SafeStr | None = None


class RequeueWith(Params):
    job_id: str
    overrides: Overrides


class ScaleDown(Params):
    job_id: str
    replicas: int = Field(default=0, ge=0, le=1000)


class DrainNode(Params):
    node: str
    reason: str = Field(max_length=200)


class OpenTicket(Params):
    job_id: str
    title: str = Field(max_length=200)
    body: str = Field(default="", max_length=4000)


@dataclass(frozen=True)
class ActionSpec:
    action_id: str
    params: type[Params]
    risk: Literal["low", "medium", "high"]
    reversible: bool
    description: str
    dry_run: Callable[[dict[str, Any]], str]
    rollback: str


def _requeue_text(p: dict[str, Any]) -> str:
    changes = ", ".join(f"{k}={v}" for k, v in p["overrides"].items())
    return f"Would resubmit job {p['job_id']} with {changes}. The original job is not modified."


CATALOG: dict[str, ActionSpec] = {
    spec.action_id: spec
    for spec in (
        ActionSpec(
            "requeue_with",
            RequeueWith,
            "medium",
            True,
            "resubmit this job with changed settings",
            _requeue_text,
            "cancel the resubmitted job",
        ),
        ActionSpec(
            "scale_down",
            ScaleDown,
            "medium",
            True,
            "reduce the replicas of this job or deployment",
            lambda p: f"Would scale {p['job_id']} to {p['replicas']} replicas.",
            "restore the previous replica count",
        ),
        ActionSpec(
            "drain_node",
            DrainNode,
            "high",
            True,
            "stop scheduling new work on this incident's node",
            lambda p: f"Would drain node {p['node']} ({p['reason']}). Running jobs finish first.",
            "resume the node",
        ),
        ActionSpec(
            "open_ticket",
            OpenTicket,
            "low",
            True,
            "open a ticket for a person to act on",
            lambda p: f"Would open a ticket: {p['title']}",
            "close the ticket",
        ),
    )
}


def enabled(policy: ActionPolicy) -> list[ActionSpec]:
    return [s for s in CATALOG.values() if s.risk != "high" or policy.high_risk != "disabled"]


def approvals_needed(policy: ActionPolicy) -> dict[str, int]:
    return {s.action_id: 2 if s.risk == "high" else 1 for s in enabled(policy)}


def catalogue_text(policy: ActionPolicy) -> str:
    lines = []
    for spec in enabled(policy):
        fields = []
        for name, info in spec.params.model_fields.items():
            if info.annotation is Overrides:
                fields.append(f"{name}: object with any of {', '.join(Overrides.model_fields)}")
            else:
                fields.append(name)
        lines.append(f"- {spec.action_id} (risk {spec.risk}): {spec.description}. params: {'; '.join(fields)}")
    return "\n".join(lines)


def validate_params(action_id: str, params: dict[str, Any], incident: IncidentIn) -> dict[str, Any]:
    """Check parameters against the schema and this incident's scope. Raises ValueError."""
    spec = CATALOG.get(action_id)
    if spec is None:
        raise ValueError(f"{action_id} is not in the allow-list")
    filled = dict(params)
    if "job_id" in spec.params.model_fields:
        filled.setdefault("job_id", incident.external_ref)
    try:
        # Validation errors echo their input, and the input can hold text copied from a log.
        clean = spec.params.model_validate(filled).model_dump(exclude_none=True)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:3])
        raise ValueError(f"invalid parameters for {action_id}: {problems}") from exc
    if clean.get("job_id", incident.external_ref) != incident.external_ref:
        raise ValueError(f"{action_id} targets a job outside this incident")
    if "node" in clean and clean["node"] != incident.node:
        raise ValueError(f"{action_id} targets a node outside this incident")
    if action_id == "requeue_with" and not clean["overrides"]:
        raise ValueError("requeue_with needs at least one override")
    return clean


def vet(
    drafts: list[ActionDraft], incident: IncidentIn, policy: ActionPolicy
) -> tuple[list[ActionProposal], list[str]]:
    """Risk, reversibility and dry-run text come from the catalogue, never from the model."""
    proposals: list[ActionProposal] = []
    blocked: list[str] = []
    allowed = {s.action_id for s in enabled(policy)}
    for draft in drafts:
        if draft.action_id not in allowed:
            blocked.append(f"{draft.action_id} is disabled by policy")
            continue
        try:
            params = validate_params(draft.action_id, draft.params, incident)
        except ValueError as exc:
            blocked.append(str(exc))
            continue
        spec = CATALOG[draft.action_id]
        proposals.append(
            ActionProposal(
                action_id=spec.action_id,
                params=params,
                risk=spec.risk,
                reversible=spec.reversible,
                dry_run=spec.dry_run(params),
                rationale=draft.rationale,
            )
        )
    return proposals, blocked


def ticket(incident: IncidentIn, title: str, body: str) -> ActionProposal:
    """The safe default when a model gives no usable action."""
    params = {"job_id": incident.external_ref, "title": title[:200], "body": body[:4000]}
    spec = CATALOG["open_ticket"]
    return ActionProposal(
        action_id="open_ticket",
        params=params,
        risk=spec.risk,
        reversible=spec.reversible,
        dry_run=spec.dry_run(params),
        rationale="No automatic fix passed policy, so a person should decide.",
    )
