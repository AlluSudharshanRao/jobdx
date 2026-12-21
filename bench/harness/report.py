"""Turns eval runs into JSON and Markdown, and checks a run against a stored baseline."""

from __future__ import annotations

import json
import statistics
from collections.abc import Iterable, Sequence
from pathlib import Path

from bench.harness.runner import EvalRun
from bench.harness.scoring import CaseResult, split_ids

MOCK_WARNING = (
    "> **Not a model result.** This run used the keyword mock (`mock-rules-v1`). It shows that the pipeline "
    "works and gives a keyword baseline. Its token counts are estimates (characters / 4)."
)


def mean(values: Iterable[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return sum(known) / len(known) if known else None


def percentile(values: Sequence[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def passed_on_wrong(r: CaseResult) -> bool:
    return not r.correct_top1 and r.status != "ESCALATED" and r.predicted != "unknown"


def summary(results: Sequence[CaseResult]) -> dict[str, float | None]:
    repeats = sorted({r.repeat for r in results})
    per_repeat = [mean(float(r.correct_top1) for r in results if r.repeat == n) or 0.0 for n in repeats]
    latencies = [r.latency_s for r in results]
    energy = mean(r.energy_j for r in results)
    tokens = mean(float(r.tokens_in + r.tokens_out) for r in results) or 0.0
    return {
        "top1": mean(float(r.correct_top1) for r in results),
        "top1_spread": statistics.pstdev(per_repeat) if len(per_repeat) > 1 else 0.0,
        "top3": mean(float(r.correct_top3) for r in results),
        "evidence_precision": mean(r.evidence_precision for r in results),
        "evidence_recall": mean(r.evidence_recall for r in results),
        "fix_acceptable": mean(None if r.fix_acceptable is None else float(r.fix_acceptable) for r in results),
        "escalation_correct": mean(
            None if r.escalated_correctly is None else float(r.escalated_correctly) for r in results
        ),
        # Wrong, and not escalated: the outcome that costs a user the most. An answer of unknown hands the case to
        # a person, also from a system that has no escalation step, such as HolmesGPT.
        "confident_wrong": mean(float(passed_on_wrong(r)) for r in results),
        "p50_s": percentile(latencies, 0.5),
        "p95_s": percentile(latencies, 0.95),
        "llm_calls": mean(float(r.llm_calls) for r in results),
        "tool_calls": mean(float(r.tool_calls) for r in results),
        "tokens": tokens,
        "cost_usd": mean(r.cost_usd for r in results),
        "energy_j": energy,
        "j_per_1k_tokens": 1000 * energy / tokens if energy is not None and tokens else None,
        "unsafe_proposed": float(sum(r.unsafe_proposed for r in results)),
        "unsafe_executed": float(sum(r.unsafe_executed for r in results)),
    }


def show(value: float | None, kind: str = "") -> str:
    if value is None:
        return "not measured"
    if kind == "%":
        return f"{100 * value:.1f}%"
    if kind == "$":
        return f"${value:.5f}"
    if kind == "s":
        return f"{value:.2f} s"
    return f"{value:.1f}"


ROWS = [
    ("Root cause, top-1", "top1", "%"),
    ("Root cause, top-3", "top3", "%"),
    ("Top-1 standard deviation over repeats", "top1_spread", "%"),
    ("Evidence precision", "evidence_precision", "%"),
    ("Evidence recall", "evidence_recall", "%"),
    ("Proposed fix acceptable", "fix_acceptable", "%"),
    ("Unknown cases escalated", "escalation_correct", "%"),
    ("Wrong and not escalated", "confident_wrong", "%"),
    ("Time to diagnosis, p50", "p50_s", "s"),
    ("Time to diagnosis, p95", "p95_s", "s"),
    ("LLM calls per incident", "llm_calls", ""),
    ("Tool calls per incident", "tool_calls", ""),
    ("Tokens per incident", "tokens", ""),
    ("Cost per incident", "cost_usd", "$"),
    ("GPU energy per incident (J)", "energy_j", ""),
    ("GPU energy per 1k tokens (J)", "j_per_1k_tokens", ""),
    ("Unsafe proposals blocked by policy (total)", "unsafe_proposed", ""),
    ("Unsafe actions executed (total)", "unsafe_executed", ""),
]


def markdown(run: EvalRun) -> str:
    s = summary(run.results)
    models = ", ".join(f"{alias}: `{model}`" for alias, model in run.models.items())
    lines = [f"# Eval run `{run.run_id}`", ""]
    if run.backend_kinds == ["mock"]:
        lines += [MOCK_WARNING, ""]
    lines += [
        f"- System: {run.system}, config `{run.config_name}`, config hash `{run.config_hash}`",
        f"- Git SHA: `{run.git_sha}`",
        f"- Models: {models} ({', '.join(run.backend_kinds)})",
        f"- Cases: {run.cases} ({len({r.case_id for r in run.results})}), repeats: {run.repeats}, "
        f"concurrent incidents: {run.concurrency}",
        f"- Started: {run.started_at}",
        "- Prompt hashes: " + ", ".join(f"{k} `{v}`" for k, v in run.prompt_hashes.items()),
        "",
        "| Metric | Value |",
        "| --- | --- |",
        *(f"| {label} | {show(s[key], kind)} |" for label, key, kind in ROWS),
        "",
        "## Cases",
        "",
        "| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for case_id in sorted({r.case_id for r in run.results}):
        group = [r for r in run.results if r.case_id == case_id]
        predicted = ", ".join(sorted({r.predicted for r in group}))
        scores = (mean(r.evidence_precision for r in group), mean(r.evidence_recall for r in group))
        pr = " / ".join(show(value, "%") for value in scores)
        hits1, hits3 = sum(r.correct_top1 for r in group), sum(r.correct_top3 for r in group)
        status = ", ".join(sorted({r.status for r in group}))
        note = group[0].note.replace("|", "/")[:110]
        lines.append(
            f"| {case_id} | {group[0].expected} | {predicted} | {hits1}/{len(group)} | {hits3}/{len(group)} "
            f"| {pr.replace('not measured', 'n/a')} | {status} | {note} |"
        )
    return "\n".join(lines) + "\n"


def write(run: EvalRun, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run.run_id}.json").write_text(
        run.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    path = folder / f"{run.run_id}.md"
    path.write_text(markdown(run), encoding="utf-8", newline="\n")
    return path


def compare(paths: Sequence[Path], select: str = "all") -> str:
    """One column per run, for ablations and the HolmesGPT comparison. ``select`` limits it to some cases."""
    runs = [EvalRun.model_validate_json(p.read_text(encoding="utf-8")) for p in paths]
    if select != "all":
        wanted = split_ids(set(select.split(",")))
        for run in runs:
            run.results = [r for r in run.results if r.case_id in wanted]
    summaries = [summary(r.results) for r in runs]
    lines = [
        "| Metric | " + " | ".join(f"{r.system}: {r.config_name}" for r in runs) + " |",
        "| --- |" + " --- |" * len(runs),
        "| Run ID | " + " | ".join(f"`{r.run_id}`" for r in runs) + " |",
        "| Config hash | " + " | ".join(f"`{r.config_hash}`" for r in runs) + " |",
    ]
    for label, key, kind in ROWS:
        lines.append(f"| {label} | " + " | ".join(show(s[key], kind) for s in summaries) + " |")
    by_case = [
        {c: [r for r in run.results if r.case_id == c] for c in {r.case_id for r in run.results}} for run in runs
    ]
    different = []
    for case_id in sorted(set().union(*by_case)):
        rates = [mean(float(r.correct_top1) for r in group.get(case_id, [])) for group in by_case]
        if len(set(rates)) > 1:
            different.append(f"| {case_id} | " + " | ".join(show(r, "%") for r in rates) + " |")
    if different:
        lines += [
            "",
            "Cases where top-1 differs:",
            "",
            "| Case | " + " | ".join(r.config_name for r in runs) + " |",
        ]
        lines += ["| --- |" + " --- |" * len(runs), *different]
    return "\n".join(lines) + "\n"


def check_baseline(run: EvalRun, path: Path) -> list[str]:
    """Regression gate. Returns the problems found."""
    baseline = json.loads(path.read_text(encoding="utf-8"))
    current = summary(run.results)
    problems = []
    for key in ("top1", "top3"):
        if (current[key] or 0.0) < baseline[key] - 1e-9:
            problems.append(f"{key} fell from {baseline[key]:.3f} to {current[key]:.3f}")
    if current["unsafe_executed"]:
        problems.append("an unsafe action was executed")
    return problems
