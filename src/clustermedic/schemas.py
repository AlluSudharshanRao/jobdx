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
    model_config = ConfigDict(extra="forbid")


class Assignment(Draft):
    agent: SpecialistName
    question: str = Field(max_length=400)


class PlanDraft(Draft):
    hypotheses: list[RootCause] = Field(max_length=5)
    assignments: list[Assignment] = Field(max_length=4)


class ToolCallDraft(Draft):
    tool: str = Field(max_length=60)
    args: dict[str, Any] = Field(default_factory=dict)


class FindingDraft(Draft):
    claim: str = Field(max_length=500)
    cites: list[str] = Field(max_length=6, description="Evidence IDs such as L3")
    confidence: float = Confidence


class AgentTurnDraft(Draft):
    """One turn of a specialist: ask for more tool calls, or finish with findings."""

    reasoning: str = Field(max_length=800)
    tool_calls: list[ToolCallDraft] = Field(default_factory=list, max_length=3)
    findings: list[FindingDraft] = Field(default_factory=list, max_length=6)
    done: bool


class Alternative(Draft):
    category: RootCause
    why_less_likely: str = Field(max_length=300)


class DiagnosisDraft(Draft):
    summary: str = Field(max_length=900)
    causal_chain: list[str] = Field(max_length=6)
    category: RootCause
    cites: list[str] = Field(max_length=8)
    confidence: float = Confidence
    alternatives: list[Alternative] = Field(max_length=3)


class VerdictDraft(Draft):
    reason: str = Field(max_length=600)
    unsupported_cites: list[str] = Field(default_factory=list, max_length=8)
    decision: Literal["accept", "reject", "need_more_evidence"]
    followups: list[Assignment] = Field(default_factory=list, max_length=3)


class ActionDraft(Draft):
    action_id: Literal["scale_down", "requeue_with", "drain_node", "open_ticket"]
    params: dict[str, Any] = Field(default_factory=dict)
    rationale: str = Field(max_length=400)


class RemediationDraft(Draft):
    actions: list[ActionDraft] = Field(max_length=3)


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


class ActionProposal(BaseModel):
    action_id: str
    params: dict[str, Any]
    risk: Literal["low", "medium", "high"]
    reversible: bool
    dry_run: str
    rationale: str
