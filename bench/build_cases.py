"""Writes bench/cases/ from the definitions in case_defs.py, deterministically.

Lines that count as evidence are marked in the definitions: ``!!`` for key evidence a good diagnosis
should find, ``!`` for lines that also support the cause. The markers are removed here and turned
into the ``expected_evidence`` refs of case.yaml, so refs can never drift from the text.

Run: python -m bench.build_cases
"""

from __future__ import annotations

import json
import random
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
HARD = ROOT / "cases_hard"  # kept apart, so that results on the 31 cases stay comparable
START = datetime(2026, 12, 14, 8, 0, 0, tzinfo=UTC)

Phase = tuple[int, float, float]  # number of samples, level, jitter


@dataclass
class Case:
    id: str
    category: str
    title: str
    difficulty: str
    description: str
    logs: dict[str, list[str]]
    fixes: list[dict[str, Any]]
    script: list[str] = field(default_factory=list)
    pod: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    versions: dict[str, str] = field(default_factory=dict)
    series: dict[str, list[Phase]] = field(default_factory=dict)  # "NAME" or "NAME{gpu=1}" -> phases
    key_series: list[str] = field(default_factory=list)
    key_versions: list[str] = field(default_factory=list)
    xid: list[dict[str, Any]] = field(default_factory=list)
    throttle: list[dict[str, Any]] = field(default_factory=list)
    repo: dict[str, list[str]] = field(default_factory=dict)
    sacct: dict[str, str] = field(default_factory=dict)
    gpus: int = 2
    gpu_gb: int = 24
    tags: list[str] = field(default_factory=list)
    provenance: str = "synthetic"
    metrics: bool = True


class Marks:
    """Collects refs of marked lines while removing the markers."""

    def __init__(self) -> None:
        self.key: list[str] = []
        self.support: list[str] = []

    def strip(self, lines: list[str], prefix: str) -> str:
        out = []
        for n, line in enumerate(lines, start=1):
            ref = f"{prefix}#L{n}"
            if line.startswith("!!"):
                self.key.append(ref)
                line = line[2:]
            elif line.startswith("!"):
                self.support.append(ref)
                line = line[1:]
            out.append(line)
        return "\n".join(out) + "\n"


def stamp(lines: list[str], rng: random.Random) -> list[str]:
    """Expand ``@steps`` and prefix a timestamp to lines that start with ``~``."""
    now = START
    out: list[str] = []
    for line in lines:
        if line.startswith("@steps "):
            # @steps first last seconds_per_step loss
            first, last, seconds, loss = line.split()[1:5]
            for step in range(int(first), int(last) + 1, 10):
                now += timedelta(seconds=float(seconds) * 10)
                value = float(loss) * (0.97 ** (step / 10)) + rng.uniform(0, 0.05)
                took = float(seconds) * rng.uniform(0.97, 1.03)
                out.append(
                    f"{now:%Y-%m-%d %H:%M:%S} INFO trainer: step={step} loss={value:.4f} step_time={took:.3f}s"
                )
            continue
        mark = "!!" if line.startswith("!!") else "!" if line.startswith("!") else ""
        body = line[len(mark) :]
        if body.startswith("~"):
            now += timedelta(seconds=rng.uniform(0.5, 4))
            body = f"{now:%Y-%m-%d %H:%M:%S} {body[1:]}"
        out.append(mark + body)
    return out


def healthy(gpus: int, gpu_gb: int) -> dict[str, list[Phase]]:
    base: dict[str, list[Phase]] = {"node_cpu_utilisation": [(40, 38, 5)]}
    for g in range(min(gpus, 2)):  # two GPUs are enough to compare, and keep prompts short
        base |= {
            f"DCGM_FI_DEV_GPU_UTIL{{gpu={g}}}": [(40, 96, 2)],
            f"DCGM_FI_DEV_FB_USED{{gpu={g}}}": [(3, gpu_gb * 300, 50), (37, gpu_gb * 780, 60)],
            f"DCGM_FI_DEV_POWER_USAGE{{gpu={g}}}": [(40, 285, 8)],
            f"DCGM_FI_DEV_SM_CLOCK{{gpu={g}}}": [(40, 1905, 12)],
            f"DCGM_FI_DEV_GPU_TEMP{{gpu={g}}}": [(4, 48, 2), (36, 66, 1.5)],
        }
    return base


def build(case: Case, index: int, root: Path = CASES) -> None:
    rng = random.Random(case.id)
    marks = Marks()
    folder = root / case.id
    node = f"gn{index:03d}"
    job_id = f"{48_100 + index * 37}"
    incident: dict[str, Any] = {
        "source": "k8s" if case.pod else "slurm",
        "external_ref": job_id,
        "title": case.title,
        "node": node,
    }
    if case.pod:
        incident |= {"namespace": "ml-serving", "pod": f"vllm-serve-{job_id}"}
    if case.repo:
        incident |= {"repo": f"repo-{job_id}", "repo_ref": "HEAD"}

    def write(path: str, text: str) -> None:
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")

    def dump(path: str, value: Any) -> None:
        write(path, json.dumps(value, indent=1) + "\n")

    def fill(lines: list[str]) -> list[str]:
        return [line.replace("$JOB", job_id).replace("$NODE", node) for line in lines]

    for name, lines in case.logs.items():
        text = lines if case.provenance == "live" else stamp(lines, rng)
        write(f"logs/{name}", marks.strip(fill(text), f"log:{name}"))
    if case.pod:
        write("config/pod.yaml", marks.strip(fill(case.pod), "config:pod"))
        dump("config/events.json", marks.strip(fill(case.events), "config:pod_events").splitlines())
    else:
        write("config/job_script.sh", marks.strip(fill(case.script), "config:job_script"))
        record = {"State": "FAILED", "ExitCode": "1:0", "Elapsed": "01:12:44", "NodeList": node}
        dump("config/sacct.json", record | {"AllocTRES": f"gres/gpu={case.gpus}"} | case.sacct)
    dump("config/versions.json", case.versions)
    marks.key += [f"config:versions#{v}" for v in case.key_versions]
    dump("config/node.json", {"NodeName": node, "State": "IDLE", "Gres": f"gpu:{case.gpus}"})
    for path, lines in case.repo.items():
        write(f"repo/repo-{job_id}/HEAD/{path}", marks.strip(fill(lines), f"config:git/{path}"))

    if case.metrics:
        recorded = []
        for name, phases in (healthy(case.gpus, case.gpu_gb) | case.series).items():
            metric, _, label = name.rstrip("}").partition("{")
            labels = dict(pair.split("=") for pair in label.split(",") if pair)
            values = [max(0.0, round(level + rng.uniform(-j, j), 3)) for n, level, j in phases for _ in range(n)]
            recorded.append({"metric": {"__name__": metric, **labels}, "step": "60s", "values": values})
        dump("metrics/prometheus.json", recorded)
        marks.key += [f"metric:{name}" for name in case.key_series]
        dump("metrics/nvml.json", {"energy": [], "throttle": case.throttle, "xid": case.xid})
        marks.key += [f"metric:nvml.xid/{node}#{i}" for i in range(1, len(case.xid) + 1)]
        marks.key += [f"metric:nvml.throttle/{node}#{i}" for i in range(1, len(case.throttle) + 1)]

    meta = {
        "id": case.id,
        "category": case.category,
        "difficulty": case.difficulty,
        "provenance": case.provenance,
        "tags": case.tags,
        "description": case.description,
        "incident": incident,
        "expected_evidence": {"key": marks.key, "supporting": marks.support},
        "acceptable_fixes": case.fixes,
    }
    write("case.yaml", yaml.safe_dump(meta, sort_keys=False, width=110))


def main() -> None:
    from bench import case_defs, hard_defs

    # Hard cases are numbered from 101, so that their job IDs and node names differ from the first 31.
    for root, cases, first in ((CASES, case_defs.ALL, 1), (HARD, hard_defs.ALL, 101)):
        if root.exists():
            shutil.rmtree(root)
        for index, case in enumerate(cases, start=first):
            build(case, index, root)
        print(f"wrote {len(cases)} cases to {root}")


if __name__ == "__main__":
    main()
