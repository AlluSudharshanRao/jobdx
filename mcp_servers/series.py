"""Turn a metric time series into one compact, citable line."""

from __future__ import annotations

from collections.abc import Sequence

from clustermedic.schemas import EvidenceKind, ToolItem

NOISE_LABELS = {"__name__", "job_id", "hpc_job", "instance", "job", "UUID", "modelName", "Hostname"}


def number(value: float) -> str:
    return f"{value:.4g}" if abs(value) < 10_000 else f"{value:.0f}"


def sample(values: Sequence[float], points: int = 12) -> list[float]:
    if len(values) <= points:
        return list(values)
    step = (len(values) - 1) / (points - 1)
    return [values[round(i * step)] for i in range(points)]


def describe(metric: dict[str, str], values: Sequence[float], step: str = "") -> ToolItem:
    labels = ",".join(f"{k}={v}" for k, v in sorted(metric.items()) if k not in NOISE_LABELS)
    name = metric.get("__name__", "value") + (f"{{{labels}}}" if labels else "")
    every = f" step={step}" if step else ""
    stats = (
        f"min={number(min(values))} mean={number(sum(values) / len(values))} max={number(max(values))} "
        f"first={number(values[0])} last={number(values[-1])} n={len(values)}{every}"
    )
    points = " ".join(number(v) for v in sample(values))
    return ToolItem(ref=f"metric:{name}", kind=EvidenceKind.METRIC, text=f"{name}: {stats} points=[{points}]")
