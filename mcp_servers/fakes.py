"""Fake backends that replay recorded benchmark cases. Agents cannot tell them from real ones."""

from __future__ import annotations

import difflib
import json
import re
from pathlib import Path
from typing import Any

import yaml

from clustermedic.schemas import ToolItem
from mcp_servers.contract import NotFound, Unavailable
from mcp_servers.series import describe

_SELECTOR = re.compile(r"([a-zA-Z_:][\w:]*)?\s*\{([^}]*)\}|([a-zA-Z_:][\w:]*)")
_MATCHER = re.compile(r'(\w+)\s*(=~|!~|!=|=)\s*"([^"]*)"')
_FUNCTIONS = {"rate", "irate", "increase", "avg", "max", "min", "sum", "by", "without", "avg_over_time",
              "max_over_time", "min_over_time", "delta", "histogram_quantile", "topk", "count"}  # fmt: skip


class CaseLibrary:
    """Finds the recorded case behind a job, pod or node name."""

    def __init__(self, root: Path) -> None:
        self.by_job: dict[str, Path] = {}
        self.by_node: dict[str, Path] = {}
        self.by_pod: dict[tuple[str, str], Path] = {}
        for file in sorted(root.glob("*/case.yaml")):
            incident: dict[str, Any] = yaml.safe_load(file.read_text(encoding="utf-8"))["incident"]
            self.by_job[incident["external_ref"]] = file.parent
            if incident.get("node"):
                self.by_node[incident["node"]] = file.parent
            if incident.get("pod"):
                self.by_pod[(incident["namespace"], incident["pod"])] = file.parent

    def job(self, job_id: str) -> Path:
        if job_id not in self.by_job:
            raise NotFound(f"no job {job_id}")
        return self.by_job[job_id]

    def node(self, node: str) -> Path:
        if node not in self.by_node:
            raise NotFound(f"no node {node}")
        return self.by_node[node]

    def pod(self, namespace: str, pod: str) -> Path:
        if (namespace, pod) not in self.by_pod:
            raise NotFound(f"no pod {namespace}/{pod}")
        return self.by_pod[(namespace, pod)]


def read(path: Path) -> str:
    if not path.is_file():
        raise NotFound(f"no {path.stem} recorded for this job")
    text = path.read_text(encoding="utf-8")
    if text.startswith("UNAVAILABLE"):  # lets a case simulate an outage of one source
        raise Unavailable(text.partition(":")[2].strip() or "source is down")
    return text


def read_json(path: Path) -> Any:
    return json.loads(read(path))


class FakeLogs:
    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    async def files(self, job_id: str) -> dict[str, str]:
        found = sorted((self.library.job(job_id) / "logs").glob("*"))
        if not found:
            raise NotFound(f"no logs for {job_id}")
        return {f.name: read(f) for f in found}


class FakePrometheus:
    """Understands selectors. Functions around a selector are ignored and the raw series is returned."""

    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    def _series(self, promql: str) -> list[tuple[dict[str, str], list[float], str]]:
        name, matchers = None, []
        for match in _SELECTOR.finditer(promql):
            candidate = match.group(1) or match.group(3)
            if candidate in _FUNCTIONS:
                continue
            name, matchers = candidate, _MATCHER.findall(match.group(2) or "")
            break
        job = next((v for k, op, v in matchers if k == "job_id" and op == "="), None)
        if job is None:
            raise NotFound('the query needs a job_id label, for example DCGM_FI_DEV_GPU_UTIL{job_id="123"}')
        out = []
        for series in read_json(self.library.job(job) / "metrics" / "prometheus.json"):
            metric: dict[str, str] = series["metric"]
            if name and metric["__name__"] != name:
                continue
            if all(_matches(metric, k, op, v) for k, op, v in matchers if k != "job_id"):
                out.append((metric, [float(v) for v in series["values"]], str(series.get("step", "30s"))))
        return out

    async def query_range(self, promql: str, start: str | None, end: str | None, step: str) -> list[ToolItem]:
        return [describe(metric, values, step) for metric, values, step in self._series(promql)]

    async def instant(self, promql: str) -> list[ToolItem]:
        return [describe(metric, values[-1:]) for metric, values, _step in self._series(promql)]


def _matches(metric: dict[str, str], key: str, op: str, value: str) -> bool:
    actual = metric.get(key, "")
    if op in ("=", "!="):
        return (actual == value) == (op == "=")
    try:
        return bool(re.fullmatch(value, actual)) == (op == "=~")
    except re.error as exc:
        raise NotFound(f"bad regular expression in query: {exc}") from exc


class FakeNvml:
    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    async def events(self, node: str, what: str, gpu: int | None, start: str | None, end: str | None) -> list[str]:
        rows: list[dict[str, Any]] = read_json(self.library.node(node) / "metrics" / "nvml.json")[what]
        return [
            " ".join(f"{k}={v}" for k, v in row.items()) for row in rows if gpu is None or row.get("gpu") == gpu
        ]


class FakeSlurm:
    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    async def sacct(self, job_id: str) -> dict[str, str]:
        return dict(read_json(self.library.job(job_id) / "config" / "sacct.json"))

    async def job_script(self, job_id: str) -> str:
        return read(self.library.job(job_id) / "config" / "job_script.sh")

    async def node_state(self, node: str) -> dict[str, str]:
        return dict(read_json(self.library.node(node) / "config" / "node.json"))


class FakeK8s:
    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    async def get_pod(self, namespace: str, pod: str) -> str:
        return read(self.library.pod(namespace, pod) / "config" / "pod.yaml")

    async def events(self, namespace: str, pod: str) -> list[str]:
        return list(read_json(self.library.pod(namespace, pod) / "config" / "events.json"))

    async def logs(self, namespace: str, pod: str) -> str:
        folder = self.library.pod(namespace, pod) / "logs"
        return "\n".join(read(f) for f in sorted(folder.glob("*")))


class FakeGit:
    """Serves ``repo/`` of a case. Refs are folders, and HEAD is the only one most cases have."""

    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    def _tree(self, repo: str, ref: str) -> Path:
        for folder in self.library.by_job.values():
            tree = folder / "repo" / repo / ref
            if tree.is_dir():
                return tree
        raise NotFound(f"no repository {repo} at {ref}")

    async def read_file(self, repo: str, ref: str, path: str) -> str:
        return read(self._tree(repo, ref) / path)

    async def diff(self, repo: str, ref_a: str, ref_b: str) -> str:
        a, b = self._tree(repo, ref_a), self._tree(repo, ref_b)
        names = sorted({p.relative_to(t).as_posix() for t in (a, b) for p in t.rglob("*") if p.is_file()})
        out: list[str] = []
        for name in names:
            before, after = ((t / name) for t in (a, b))
            old = before.read_text(encoding="utf-8").splitlines() if before.is_file() else []
            new = after.read_text(encoding="utf-8").splitlines() if after.is_file() else []
            out += difflib.unified_diff(old, new, f"a/{name}", f"b/{name}", lineterm="")
        return "\n".join(out)


class FakeEnv:
    def __init__(self, library: CaseLibrary) -> None:
        self.library = library

    async def versions(self, job_id: str) -> dict[str, str]:
        return dict(read_json(self.library.job(job_id) / "config" / "versions.json"))
