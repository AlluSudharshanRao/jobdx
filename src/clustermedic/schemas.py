"""Typed contracts shared by agents, tools, storage and the API.

Models ending in ``Draft`` are what an LLM is asked to produce. Everything else is
built by our own code from drafts after validation, so a model can never set fields
such as an action's risk level or the text of a piece of evidence.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RootCause(StrEnum):
    CUDA_OOM_BATCH = "cuda_oom_batch"
    CUDA_OOM_SEQ_LEN = "cuda_oom_seq_len"
    VLLM_KV_CACHE_EXHAUSTED = "vllm_kv_cache_exhausted"
    NCCL_TIMEOUT = "nccl_timeout"
    CUDA_DRIVER_MISMATCH = "cuda_driver_mismatch"
    LIBRARY_ABI_MISMATCH = "library_abi_mismatch"
    DATALOADER_STALL = "dataloader_stall"
    DISK_FULL = "disk_full"
    POWER_OR_THERMAL_THROTTLING = "power_or_thermal_throttling"
    BAD_PARALLELISM_CONFIG = "bad_parallelism_config"
    PERMISSION_OR_PATH = "permission_or_path"
    GPU_HARDWARE_FAULT = "gpu_hardware_fault"
    DATA_SOURCE_UNREACHABLE = "data_source_unreachable"
    CPU_BOUND_INPUT_PIPELINE = "cpu_bound_input_pipeline"
    UNKNOWN = "unknown"


class EvidenceKind(StrEnum):
    LOG = "log"
    METRIC = "metric"
    CONFIG = "config"
    DOC = "doc"


class AgentName(StrEnum):
    SUPERVISOR = "supervisor"
    LOG = "log"
    METRICS = "metrics"
    CONFIG = "config"
    KNOWLEDGE = "knowledge"
    SINGLE = "single"
    VERIFIER = "verifier"
    REMEDIATION = "remediation"


SpecialistName = Literal["log", "metrics", "config", "knowledge"]
Confidence = Field(ge=0.0, le=1.0)


# --------------------------------------------------------------------------- tools
class ToolItem(BaseModel):
    """One citable unit of tool output: a log line, a metric series, a config line."""

    ref: str
    kind: EvidenceKind
    text: str


class ToolData(BaseModel):
    items: list[ToolItem] = Field(default_factory=list)
    truncated: bool = False
    more: str | None = None  # how to fetch what was cut


class ToolResult(BaseModel):
    """Contract for every tool: ``{ok, data, error, source_ref}``."""

    ok: bool
    data: ToolData | None = None
    error: str | None = None
    source_ref: str | None = None


# ------------------------------------------------------------------------ incident
class IncidentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Literal["slurm", "k8s", "alertmanager", "api"] = "api"
    external_ref: str = Field(min_length=1, max_length=200, description="Job ID or namespace/pod")
    title: str = Field(min_length=1, max_length=500)
    severity: Literal["info", "warning", "critical"] = "warning"
    node: str | None = Field(default=None, max_length=200)
    namespace: str | None = Field(default=None, max_length=200)
    pod: str | None = Field(default=None, max_length=200)
    repo: str | None = Field(default=None, max_length=200)
    repo_ref: str | None = Field(default=None, max_length=100)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    dedupe_hint: str | None = Field(default=None, max_length=200)

    def fingerprint(self) -> str:
        raw = "|".join([self.source, self.external_ref, self.title.lower().strip(), self.dedupe_hint or ""])
        return hashlib.sha256(raw.encode()).hexdigest()[:32]


# ------------------------------------------------------------------- LLM draft outputs
class Draft(BaseModel):
    """A form that a model fills in.

    A model server only blocks output that does not fit the form. It does not tell the model what the
    fields are for, so the form is also written into the prompt.
    """

    model_config = ConfigDict(extra="forbid")

    @classmethod
    def form(cls) -> dict[str, Any]:
        """JSON schema with every field required: models skip what they may skip, even the main result."""
        schema = cls.model_json_schema()
        for part in [schema, *schema.get("$defs", {}).values()]:
            if "properties" in part:
                part["required"] = list(part["properties"])
        return schema

    @classmethod
    def instructions(cls) -> str:
        """The form in words."""
        schema = cls.form()
        lines = _describe(schema, schema.get("$defs", {}), "")
        return "Your reply is one JSON object with exactly these fields, in this order:\n" + "\n".join(lines)


def _describe(part: dict[str, Any], defs: dict[str, Any], indent: str) -> list[str]:
    lines = []
    for name, field in part["properties"].items():
        kind, inner = _kind(field, defs)
        about = f". {field['description']}" if "description" in field else ""
        lines.append(f'{indent}- "{name}": {kind}{about}')
        if inner:
            lines += _describe(inner, defs, indent + "  ")
    return lines


def _kind(field: dict[str, Any], defs: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
    """The type of a field in words, and the form inside it if there is one."""
    if "$ref" in field:
        field = defs[field["$ref"].rsplit("/", 1)[-1]]
    if "enum" in field:
        few = len(field["enum"]) <= 5
        return ("one of " + ", ".join(field["enum"]) if few else "one of the category names above"), None
    if field.get("type") == "array":
        kind, inner = _kind(field["items"], defs)
        return f"list of at most {field['maxItems']}, each {'with these fields' if inner else kind}", inner
    if field.get("type") == "object":
        return "object", field if "properties" in field else None
    if field.get("type") == "string":
        return f"text of at most {field['maxLength']} characters" if "maxLength" in field else "text", None
    return {"boolean": "true or false", "number": "number from 0 to 1"}[field["type"]], None


class Assignment(Draft):
    agent: SpecialistName
    question: str = Field(max_length=400, description="One specific question")


class PlanDraft(Draft):
    hypotheses: list[RootCause] = Field(max_length=5, description="Most likely first")
    assignments: list[Assignment] = Field(max_length=4, description="One for each specialist that should work")


class ToolCallDraft(Draft):
    tool: str = Field(max_length=60, description="Name from the list of available tools")
    args: dict[str, Any] = Field(default_factory=dict, description="The arguments of that tool")


class FindingDraft(Draft):
    claim: str = Field(max_length=500, description="One fact, and what it says about the cause")
    cites: list[str] = Field(max_length=6, description="Evidence IDs of the lines that show it, such as L3")
    confidence: float = Confidence


class AgentTurnDraft(Draft):
    """One turn of a specialist: ask for more tool calls, or finish with findings."""

    reasoning: str = Field(max_length=800, description="Your private notes. No other agent reads them")
    tool_calls: list[ToolCallDraft] = Field(
        default_factory=list, max_length=3, description="What you still need to look up. Empty if you have enough"
    )
    findings: list[FindingDraft] = Field(
        default_factory=list,
        max_length=6,
        description="Everything you found out, most important first. The other agents see only this, so it must "
        "not be empty when tool_calls is empty",
    )
    done: bool = Field(description="True when you need no more tools")


class Alternative(Draft):
    category: RootCause
    why_less_likely: str = Field(max_length=300, description="One sentence")


class DiagnosisDraft(Draft):
    summary: str = Field(max_length=900, description="What happened and why, in two or three sentences")
    causal_chain: list[str] = Field(max_length=6, description="Short steps from the cause to the reported symptom")
    category: RootCause = Field(description="The root cause")
    cites: list[str] = Field(
        max_length=8,
        description="Evidence IDs of the one to four lines that show this cause, strongest first. Leave out lines "
        "that only show normal behaviour",
    )
    confidence: float = Confidence
    alternatives: list[Alternative] = Field(max_length=3, description="The next most plausible, best first")


class LineCheck(Draft):
    cite: str = Field(max_length=20, description="Evidence ID of the cited line")
    shows: str = Field(max_length=250, description="What this line says happened")
    supports: bool = Field(description="True if that fits the category under review")


class VerdictDraft(Draft):
    checks: list[LineCheck] = Field(max_length=8, description="Every cited line, one by one")
    contradicted_by: list[str] = Field(
        default_factory=list,
        max_length=4,
        description="Evidence IDs of lines that speak against this category. Empty if there are none",
    )
    reason: str = Field(
        max_length=600, description="One or two sentences: what speaks for this category and what against it"
    )
    decision: Literal["accept", "reject", "need_more_evidence"]
    followups: list[Assignment] = Field(
        default_factory=list,
        max_length=3,
        description="Only with need_more_evidence: which specialist should look up which missing fact",
    )


class ReadingDraft(Draft):
    failure: str = Field(max_length=300, description="What these lines say went wrong, in plain words")
    category: RootCause = Field(description="The category whose description says exactly that, or unknown")


class ActionDraft(Draft):
    action_id: Literal["scale_down", "requeue_with", "drain_node", "open_ticket"]
    params: dict[str, Any] = Field(default_factory=dict, description="The parameters that the catalogue lists")
    rationale: str = Field(max_length=400, description="Why this fixes the cause")


class RemediationDraft(Draft):
    actions: list[ActionDraft] = Field(max_length=3)


FORMS: tuple[type[Draft], ...] = (
    PlanDraft,
    AgentTurnDraft,
    DiagnosisDraft,
    VerdictDraft,
    ReadingDraft,
    RemediationDraft,
)


# ------------------------------------------------------------------------- domain
class Evidence(BaseModel):
    """A cited item. ``excerpt`` is copied from the tool result, never from the model."""

    id: UUID
    alias: str
    kind: EvidenceKind
    ref: str
    excerpt: str
    hash: str
    agent: AgentName
    server: str
    tool: str
    args: dict[str, Any]


class Finding(BaseModel):
    agent: AgentName
    claim: str
    evidence: list[str]  # aliases, resolvable in IncidentContext.evidence
    confidence: float = Confidence


class Plan(BaseModel):
    hypotheses: list[RootCause]
    assignments: list[Assignment]


class Diagnosis(BaseModel):
    category: RootCause
    summary: str
    causal_chain: list[str]
    evidence_ids: list[UUID]
    confidence: float = Confidence
    alternatives: list[Alternative]
    incomplete: bool = False
    degraded_sources: list[str] = Field(default_factory=list)


class Verdict(BaseModel):
    decision: Literal["accept", "reject", "need_more_evidence"]
    reason: str
    unsupported: list[str] = Field(default_factory=list)
    followups: list[Assignment] = Field(default_factory=list)
    by: Literal["rules", "model"] = "model"
    nothing_against: bool = False  # a cited line supports the diagnosis and no known line contradicts it


class ActionProposal(BaseModel):
    action_id: str
    params: dict[str, Any]
    risk: Literal["low", "medium", "high"]
    reversible: bool
    dry_run: str
    rationale: str
