"""Evaluate on logs we did not write: the GPUAlert corpus (MIT licence, see bench/THIRD_PARTY.md).

The corpus labels a log with one of 15 failure modes. Four of them exist in our taxonomy. The other
eleven do not, so the right answer for those is ``unknown``, which escalates to a person. Only the
log exists for each case: no metrics, job script or versions.

The corpus is not copied into this repository. To run:
  git clone https://github.com/Parv-01/gpualert-eval <dir>
  git -C <dir> checkout f402b79fec11832bfb30aa02a8ca5fc6b4548a41
  python -m bench.harness.external <dir>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

from bench.harness import report
from bench.harness.runner import EvalRun, run_eval
from clustermedic.config import ROOT

MAPPING = {
    "file_not_found": ["permission_or_path"],
    "permission": ["permission_or_path"],
    "nccl": ["nccl_timeout"],
    # A log alone does not say whether the batch or the sequence was too long.
    "cuda_oom": ["cuda_oom_batch", "cuda_oom_seq_len"],
}


def pick(rows: list[dict[str, Any]], per_mode: int, sample: int) -> list[dict[str, Any]]:
    """Samples are numbered from 1 and share no log, so a change can be tested on logs that nobody has seen."""
    chosen: list[dict[str, Any]] = []
    for number in range(sample):
        rows = [r for r in rows if r not in chosen]
        chosen = random.Random(7 + number).sample(rows, min(per_mode, len(rows)))
    return chosen


def without_label(text: str) -> str:
    """Injected failures begin with a line such as ``[inject] mode=oom_killer``, which gives the answer away."""
    return re.sub(r"^\[inject\] mode=.*\n?", "", text, flags=re.M)


def convert(corpus: Path, out: Path, per_mode: int, sample: int = 1) -> dict[str, str]:
    """Write a sample of the corpus as benchmark cases. Returns case ID to GPUAlert mode."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in (corpus / "corpus" / "labels.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        groups[row["mode"]].append(row)
    modes: dict[str, str] = {}
    for mode in sorted(groups):
        for row in pick(groups[mode], per_mode, sample):
            index = len(modes) + 1
            case_id = f"EXT-{index:03d}"
            source = (corpus / row["log_path"]).resolve()
            if not source.is_relative_to(corpus.resolve()):
                raise ValueError(f"path outside the corpus: {row['log_path']}")
            accepted = MAPPING.get(mode, ["unknown"])
            modes[case_id] = mode
            folder = out / case_id
            (folder / "logs").mkdir(parents=True)
            text = without_label(source.read_bytes().decode("utf-8", errors="replace"))
            (folder / "logs" / "train.log").write_text(text, encoding="utf-8")
            case = {
                "id": case_id,
                "category": accepted[0],
                "also_accept": accepted[1:],
                "difficulty": "external",
                "provenance": f"gpualert-{row['source']}",
                "tags": [],
                "description": f"GPUAlert {row['id']}",
                # The title must not contain the label.
                "incident": {"source": "slurm", "external_ref": f"{70_000 + index}", "title": "Slurm job failed"},
                "expected_evidence": {"key": [], "supporting": []},
                "acceptable_fixes": [{"action": "open_ticket"}],
            }
            (folder / "case.yaml").write_text(yaml.safe_dump(case, sort_keys=False), encoding="utf-8")
    return modes


def by_mode(run: EvalRun, modes: dict[str, str]) -> str:
    lines = ["", "## By GPUAlert failure mode", "", "| Mode | Right answer | Correct | Answers given |"]
    lines.append("| --- | --- | --- | --- |")
    for mode in sorted(set(modes.values())):
        group = [r for r in run.results if modes[r.case_id] == mode]
        counts = defaultdict(int)  # type: ignore[var-annotated]
        for r in group:
            counts[r.predicted] += 1
        answers = ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
        right = " or ".join(MAPPING.get(mode, ["unknown"]))
        lines.append(f"| {mode} | {right} | {sum(r.correct_top1 for r in group)}/{len(group)} | {answers} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--eval-config", type=Path, default=ROOT / "configs" / "eval" / "default.yaml")
    parser.add_argument("--per-mode", type=int, default=10)
    parser.add_argument("--sample", type=int, default=1, help="1, 2 or 3; samples share no log")
    parser.add_argument("--transcripts", type=Path, help="also write every prompt and answer to this file")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        modes = convert(args.corpus, Path(folder), args.per_mode, args.sample)
        run = asyncio.run(
            run_eval(args.eval_config, "all", 1, args.concurrency, None, Path(folder), args.transcripts)
        )
    run.run_id = run.run_id.replace(run.config_name, f"gpualert{args.sample}-{run.config_name}", 1)
    run.cases = f"GPUAlert corpus, sample {args.sample}, {args.per_mode} per failure mode, label line removed"
    path = report.write(run, args.out)
    table = by_mode(run, modes)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(table)
    print(table)
    print(f"report: {path}")


if __name__ == "__main__":
    main()
