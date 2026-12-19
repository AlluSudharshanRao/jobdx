"""The read-only MCP servers, one per system. Each takes a backend: a real one or a fake."""

from __future__ import annotations

from typing import Protocol

from mcp.server import MCPServer

from clustermedic.kb.retrieval import KnowledgeBase
from clustermedic.schemas import EvidenceKind, ToolItem, ToolResult
from mcp_servers.contract import (
    READ_ONLY,
    NotFound,
    guarded,
    lines_as_items,
    new_server,
    respond,
    safe_id,
    split_lines,
)


# --------------------------------------------------------------------------- logs
class LogBackend(Protocol):
    async def files(self, job_id: str) -> dict[str, str]:
        """File name to content. Raises NotFound."""


def logs_server(backend: LogBackend) -> MCPServer:
    server = new_server("logs", "Job logs. Read-only.")

    @server.tool(
        annotations=READ_ONLY,
        description="Find log lines containing a word or phrase, ignoring case. Separate alternatives with |. "
        "Returns the earliest matches first.",
    )
    async def search(query: str, job_id: str, file: str | None = None, limit: int = 30) -> ToolResult:
        async def work() -> ToolResult:
            # Plain substrings, not regular expressions: the query comes from a model, and one
            # bad pattern over a large log would hang the server.
            terms = [t.strip().lower() for t in query.split("|") if t.strip()]
            found = [
                item
                for name, text in (await backend.files(safe_id(job_id))).items()
                if file in (None, "", name)
                for item in lines_as_items(f"log:{name}", text, EvidenceKind.LOG)
                if any(t in item.text.lower() for t in terms)
            ]
            hits = found[: max(1, min(limit, 60))]
            return respond(f"logs.search:{query}", hits, "search for something more specific")

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Last n lines of the job's logs, shared between its files.")
    async def tail(job_id: str, n: int = 40) -> ToolResult:
        async def work() -> ToolResult:
            files = await backend.files(safe_id(job_id))
            share = max(1, min(n, 200) // max(1, len(files)))
            items = [
                item
                for name, text in files.items()
                for item in lines_as_items(f"log:{name}", text, EvidenceKind.LOG)[-share:]
            ]
            return respond("logs.tail", items, "ask for fewer lines, or use logs.search")

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Read lines start to end of one log file.")
    async def lines(job_id: str, file: str, start: int, end: int) -> ToolResult:
        async def work() -> ToolResult:
            files = await backend.files(safe_id(job_id))
            if file not in files:
                raise NotFound(f"no file {file!r}; files: {', '.join(files)}")
            low = max(1, start)
            chosen = split_lines(files[file])[low - 1 : max(low, min(end, low + 199))]
            items = lines_as_items(f"log:{file}", "\n".join(chosen), EvidenceKind.LOG, first=low)
            return respond(f"logs.lines:{file}", items, "ask for a shorter range")

        return await guarded(work())

    return server


# ---------------------------------------------------------------------- prometheus
class PromBackend(Protocol):
    async def query_range(self, promql: str, start: str | None, end: str | None, step: str) -> list[ToolItem]: ...
    async def instant(self, promql: str) -> list[ToolItem]: ...


def prometheus_server(backend: PromBackend) -> MCPServer:
    server = new_server("prometheus", "Prometheus and DCGM metrics. Read-only.")

    @server.tool(
        annotations=READ_ONLY,
        description='Query series over the job\'s lifetime, for example DCGM_FI_DEV_GPU_UTIL{job_id="123"}. '
        "Each series is summarised as min, mean, max, first, last and sampled points.",
    )
    async def query_range(
        promql: str, start: str | None = None, end: str | None = None, step: str = "30s"
    ) -> ToolResult:
        async def work() -> ToolResult:
            items = await backend.query_range(promql, start, end, step)
            return respond(f"prometheus.query_range:{promql}", items, "query one metric by name")

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Current value of a PromQL expression.")
    async def instant(promql: str) -> ToolResult:
        async def work() -> ToolResult:
            return respond(f"prometheus.instant:{promql}", await backend.instant(promql))

        return await guarded(work())

    return server


# ---------------------------------------------------------------------------- nvml
class NvmlBackend(Protocol):
    async def events(self, node: str, what: str, gpu: int | None, start: str | None, end: str | None) -> list[str]:
        """``what`` is energy, throttle or xid. Returns one text line per record."""


def nvml_server(backend: NvmlBackend) -> MCPServer:
    server = new_server("nvml", "Per-node GPU counters and events. Read-only.")

    async def fetch(node: str, what: str, gpu: int | None, start: str | None, end: str | None) -> ToolResult:
        async def work() -> ToolResult:
            rows = await backend.events(safe_id(node), what, gpu, start, end)
            items = [
                ToolItem(ref=f"metric:nvml.{what}/{node}#{i}", kind=EvidenceKind.METRIC, text=row)
                for i, row in enumerate(rows, start=1)
            ]
            return respond(f"nvml.{what}:{node}", items)

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Energy used by a node's GPUs in a time window, in joules.")
    async def energy_window(
        node: str, gpu: int | None = None, start: str | None = None, end: str | None = None
    ) -> ToolResult:
        return await fetch(node, "energy", gpu, start, end)

    @server.tool(annotations=READ_ONLY, description="Why each GPU's clocks were reduced, and for how long.")
    async def throttle_reasons(
        node: str, gpu: int | None = None, start: str | None = None, end: str | None = None
    ) -> ToolResult:
        return await fetch(node, "throttle", gpu, start, end)

    @server.tool(annotations=READ_ONLY, description="Xid errors the NVIDIA driver logged on a node.")
    async def xid_events(
        node: str, gpu: int | None = None, start: str | None = None, end: str | None = None
    ) -> ToolResult:
        return await fetch(node, "xid", gpu, start, end)

    return server


# --------------------------------------------------------------------------- slurm
class SlurmBackend(Protocol):
    async def sacct(self, job_id: str) -> dict[str, str]: ...
    async def job_script(self, job_id: str) -> str: ...
    async def node_state(self, node: str) -> dict[str, str]: ...


def fields_as_items(prefix: str, values: dict[str, str]) -> list[ToolItem]:
    return [ToolItem(ref=f"{prefix}#{k}", kind=EvidenceKind.CONFIG, text=f"{k}: {v}") for k, v in values.items()]


def slurm_server(backend: SlurmBackend) -> MCPServer:
    server = new_server("slurm", "Slurm accounting and job definitions. Read-only.")

    @server.tool(annotations=READ_ONLY, description="Slurm accounting record: state, exit code, resources.")
    async def sacct(job_id: str) -> ToolResult:
        async def work() -> ToolResult:
            return respond("slurm.sacct", fields_as_items("config:sacct", await backend.sacct(safe_id(job_id))))

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="The batch script the job was submitted with.")
    async def job_script(job_id: str) -> ToolResult:
        async def work() -> ToolResult:
            text = await backend.job_script(safe_id(job_id))
            return respond("slurm.job_script", lines_as_items("config:job_script", text, EvidenceKind.CONFIG))

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="State of a node: GPUs, memory, drain reason.")
    async def node_state(node: str) -> ToolResult:
        async def work() -> ToolResult:
            values = await backend.node_state(safe_id(node))
            return respond("slurm.node_state", fields_as_items(f"config:node/{node}", values))

        return await guarded(work())

    return server


# ----------------------------------------------------------------------------- k8s
class K8sBackend(Protocol):
    async def get_pod(self, namespace: str, pod: str) -> str: ...
    async def events(self, namespace: str, pod: str) -> list[str]: ...
    async def logs(self, namespace: str, pod: str) -> str: ...


def k8s_server(backend: K8sBackend) -> MCPServer:
    server = new_server("k8s", "Kubernetes pods and events. Read-only.")

    @server.tool(annotations=READ_ONLY, description="Pod spec and status as YAML, without secrets.")
    async def get_pod(namespace: str, pod: str) -> ToolResult:
        async def work() -> ToolResult:
            text = await backend.get_pod(safe_id(namespace), safe_id(pod))
            return respond("k8s.get_pod", lines_as_items("config:pod", text, EvidenceKind.CONFIG))

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Kubernetes events for a pod.")
    async def events(namespace: str, pod: str) -> ToolResult:
        async def work() -> ToolResult:
            rows = await backend.events(safe_id(namespace), safe_id(pod))
            return respond("k8s.events", lines_as_items("config:pod_events", "\n".join(rows), EvidenceKind.CONFIG))

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Last lines the pod printed, as Kubernetes keeps them.")
    async def logs(namespace: str, pod: str) -> ToolResult:
        async def work() -> ToolResult:
            text = await backend.logs(safe_id(namespace), safe_id(pod))
            return respond("k8s.logs", lines_as_items("log:pod", text, EvidenceKind.LOG)[-60:])

        return await guarded(work())

    return server


# --------------------------------------------------------------------- git and env
class GitBackend(Protocol):
    async def read_file(self, repo: str, ref: str, path: str) -> str: ...
    async def diff(self, repo: str, ref_a: str, ref_b: str) -> str: ...


def git_server(backend: GitBackend) -> MCPServer:
    server = new_server("git", "Source repositories. Read-only.")

    @server.tool(annotations=READ_ONLY, description="Read a file from the job's repository at a commit.")
    async def read_file(path: str, repo: str, ref: str = "HEAD") -> ToolResult:
        async def work() -> ToolResult:
            text = await backend.read_file(safe_id(repo), safe_id(ref), safe_id(path))
            return respond(
                f"git.read_file:{path}", lines_as_items(f"config:git/{path}", text, EvidenceKind.CONFIG)
            )

        return await guarded(work())

    @server.tool(annotations=READ_ONLY, description="Diff between two commits of the job's repository.")
    async def diff(ref_a: str, ref_b: str, repo: str) -> ToolResult:
        async def work() -> ToolResult:
            text = await backend.diff(safe_id(repo), safe_id(ref_a), safe_id(ref_b))
            return respond("git.diff", lines_as_items("config:git_diff", text, EvidenceKind.CONFIG))

        return await guarded(work())

    return server


class EnvBackend(Protocol):
    async def versions(self, job_id: str) -> dict[str, str]: ...


def env_server(backend: EnvBackend) -> MCPServer:
    server = new_server("env", "Library, CUDA and driver versions recorded when a job started. Read-only.")

    @server.tool(annotations=READ_ONLY, description="Driver, CUDA and Python library versions of the job.")
    async def versions(job_id: str) -> ToolResult:
        async def work() -> ToolResult:
            values = await backend.versions(safe_id(job_id))
            return respond("env.versions", fields_as_items("config:versions", values))

        return await guarded(work())

    return server


# ------------------------------------------------------------------------------ kb
def kb_server(kb: KnowledgeBase) -> MCPServer:
    server = new_server("kb", "Runbooks and confirmed past incidents. Read-only.")

    @server.tool(annotations=READ_ONLY, description="Search runbooks and confirmed past incidents.")
    async def search(query: str, k: int = 4) -> ToolResult:
        rows = await kb.search(query, max(1, min(k, 8)))
        return respond(
            "kb.search", [ToolItem(ref=f"doc:{r.id}", kind=EvidenceKind.DOC, text=r.text) for r in rows]
        )

    return server
