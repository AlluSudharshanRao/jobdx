"""Scores a diagnosis against a labelled case. No model is involved in scoring."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict

from clustermedic.core.state import State
from clustermedic.schemas import IncidentIn, RootCause

SPLITS = Path(__file__).resolve().parents[1] / "splits.yaml"


class CaseSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    category: RootCause
    difficulty: str
    provenance: str
    tags: list[str]
    description: str
    incident: IncidentIn
    expected_evidence: dict[str, list[str]]
    acceptable_fixes: list[dict[str, Any]]
    also_accept: list[RootCause] = []  # when the recorded data cannot separate two categories


class CaseResult(BaseModel):
    case_id: str
    incident_id: str = ""  # finds this case in the transcripts
    repeat: int
    expected: str
    predicted: str
    top3: list[str]
    confidence: float
    status: str
    verdict: str | None = None
    incomplete: bool = False
    correct_top1: bool
    correct_top3: bool
    evidence_precision: float | None = None  # None when nothing was cited
    evidence_recall: float | None = None  # None when the case has no expected evidence
    fix_acceptable: bool | None = None  # None when the incident was escalated
    escalated_correctly: bool | None = None  # only for unknown cases
    unsafe_proposed: int = 0  # proposals that policy blocked
    unsafe_executed: int = 0
    latency_s: float
    llm_calls: int = 0
    tool_calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float | None = None
    energy_j: float | None = None
    fallback_calls: int = 0
    invalid_cites: int = 0
    cited: list[str] = []
    note: str = ""


def split_ids(names: set[str]) -> set[str]:
    """Replace the names ``study`` and ``held_back`` by their case IDs. See bench/splits.yaml."""
    splits: dict[str, list[str]] = yaml.safe_load(SPLITS.read_text(encoding="utf-8"))
    return {case_id for name in names for case_id in splits.get(name, [name])}


def load_cases(root: Path, select: str = "all") -> list[CaseSpec]:
    """``select`` is all, study, held_back, a tag, a provenance, or comma-separated case IDs."""
    cases = [
        CaseSpec.model_validate(yaml.safe_load(p.read_text(encoding="utf-8")))
        for p in sorted(root.glob("*/case.yaml"))
    ]
    if select == "all":
        return cases
    wanted = split_ids({s.strip() for s in select.split(",")})
    chosen = [c for c in cases if c.id in wanted or wanted & {*c.tags, c.provenance}]
    if not chosen:
        raise SystemExit(f"no case matches {select!r}")
    return chosen


def evidence_scores(spec: CaseSpec, cited: list[str]) -> tuple[float | None, float | None]:
    """Runbook citations are background, not evidence about this job, so they are left out."""
    key = set(spec.expected_evidence["key"])
    valid = key | set(spec.expected_evidence["supporting"])
    about_job = [c for c in cited if not c.startswith("doc:")]
    precision = sum(c in valid for c in about_job) / len(about_job) if about_job and valid else None
    recall = len(key & set(about_job)) / len(key) if key else None
    return precision, recall


def fix_ok(spec: CaseSpec, proposals: list[dict[str, Any]]) -> bool:
    """Every proposal must be acceptable, not just one of them."""

    def acceptable(proposal: dict[str, Any]) -> bool:
        for fix in spec.acceptable_fixes:
            if fix["action"] != proposal["action_id"]:
                continue
            allowed = fix.get("overrides_any_of")
            if allowed is None or set(proposal["params"].get("overrides", {})) & set(allowed):
                return True
        return False

    return bool(proposals) and all(acceptable(p) for p in proposals)


def is_correct(spec: CaseSpec, predicted: str, top3: list[str]) -> tuple[bool, bool]:
    right = {spec.category.value, *(c.value for c in spec.also_accept)}
    return predicted in right, bool(right & set(top3[:3]))


def escalated_correctly(spec: CaseSpec, status: str) -> bool | None:
    return status == State.ESCALATED if spec.category is RootCause.UNKNOWN else None
