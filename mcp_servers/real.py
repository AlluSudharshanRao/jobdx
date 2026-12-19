"""Real read-only backends: log files, Prometheus, the NVML node agent, Slurm, Kubernetes, git."""

from __future__ import annotations

import asyncio
import json
import ssl
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import yaml

from clustermedic.schemas import ToolItem
from mcp_servers.contract import NotFound, Unavailable
from mcp_servers.series import describe

MAX_LOG_BYTES = 50 * 1024 * 1024


async def run(*argv: str, timeout_s: float = 8.0) -> str:
    """Run a command without a shell. Arguments were already checked by ``safe_id``."""
    try:
        process = await asyncio.create_subprocess_exec(
            *argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
    except OSError as exc:
        raise Unavailable(f"cannot run {argv[0]}: {exc}") from exc
    try:
        async with asyncio.timeout(timeout_s):
            out, err = await process.communicate()
    except TimeoutError as exc:
        process.kill()
        await process.wait()
        raise Unavailable(f"{argv[0]} timed out") from exc
    if process.returncode:
        message = err.decode(errors="replace").strip()[:300]
        if "invalid job id" in message.lower() or "not found" in message.lower() or "does not exist" in message:
            raise NotFound(message)
        raise Unavailable(f"{argv[0]} failed: {message}")
    return out.decode(errors="replace")


async def get_json(client: httpx.AsyncClient, url: str, params: dict[str, Any] | None = None) -> Any:
    try:
        response = await client.get(url, params=params)
    except httpx.HTTPError as exc:
        raise Unavailable(type(exc).__name__) from exc
    if response.status_code == 404:
        raise NotFound("no such object")
    if response.status_code >= 500 or response.status_code in (401, 403):
        raise Unavailable(f"HTTP {response.status_code}")
    if response.status_code >= 400:
        raise NotFound(f"bad request: {response.text[:200]}")
    return response.json()


class FileLogs:
    """Log files on a shared disk. ``pattern`` contains {job_id}, for example ``*{job_id}*``."""

    def __init__(self, root: Path, pattern: str = "*{job_id}*") -> None:
        self.root = root
        self.pattern = pattern

    async def files(self, job_id: str) -> dict[str, str]:
        return await asyncio.to_thread(self._read, job_id)

    def _read(self, job_id: str) -> dict[str, str]:
        if not self.root.is_dir():
            raise Unavailable(f"log folder {self.root} is not mounted")
        paths = sorted(p for p in self.root.glob(self.pattern.format(job_id=job_id)) if p.is_file())
        if not paths:
            raise NotFound(f"no log files for job {job_id}")
        out = {}
        for path in paths:
            with path.open("rb") as f:  # bounded, so one huge log cannot exhaust the server
                out[path.name] = f.read(MAX_LOG_BYTES).decode(errors="replace")
        return out


class Prometheus:
    def __init__(self, base_url: str, client: httpx.AsyncClient) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = client

    async def query_range(self, promql: str, start: str | None, end: str | None, step: str) -> list[ToolItem]:
        finish = datetime.fromisoformat(end) if end else datetime.now(UTC)
        begin = datetime.fromisoformat(start) if start else finish - timedelta(hours=1)
        params = {"query": promql, "start": begin.timestamp(), "end": finish.timestamp(), "step": step}
        body = await get_json(self.client, f"{self.base_url}/api/v1/query_range", params)
        out = []
        for series in body["data"]["result"]:
            values = [float(v) for _t, v in series["values"] if v not in ("NaN", "+Inf", "-Inf")]
            if values:
                out.append(describe(series["metric"], values, step))
        return out

    async def instant(self, promql: str) -> list[ToolItem]:
        body = await get_json(self.client, f"{self.base_url}/api/v1/query", {"query": promql})
        if body["data"]["resultType"] == "scalar":
            return [describe({"__name__": promql[:80]}, [float(body["data"]["result"][1])])]
        return [describe(s["metric"], [float(s["value"][1])]) for s in body["data"]["result"]]


class NodeAgentNvml:
    """Asks the small HTTP agent that runs on every GPU node (see node_agent.py)."""

    def __init__(self, client: httpx.AsyncClient, url: str = "http://{node}:9410") -> None:
        self.client = client
        self.url = url

    async def events(self, node: str, what: str, gpu: int | None, start: str | None, end: str | None) -> list[str]:
        params = {k: v for k, v in {"gpu": gpu, "start": start, "end": end}.items() if v is not None}
        rows = await get_json(self.client, f"{self.url.format(node=node)}/{what}", params)
        return [" ".join(f"{k}={v}" for k, v in row.items()) for row in rows]


class Slurm:
    """``prefix`` is usually empty, or ("ssh", "login-node") when the server runs off the cluster."""

    FIELDS = "JobID,JobName,State,ExitCode,DerivedExitCode,Elapsed,Timelimit,NodeList,AllocTRES,MaxRSS,Reason"

    def __init__(self, prefix: tuple[str, ...] = ()) -> None:
        self.prefix = prefix

    async def sacct(self, job_id: str) -> dict[str, str]:
        out = await run(*self.prefix, "sacct", "-j", job_id, "--parsable2", f"--format={self.FIELDS}")
        header, *rows = out.strip().splitlines() or [""]
        if not rows:
            raise NotFound(f"no accounting record for {job_id}")
        names = header.split("|")
        fields = {}
        for row in rows[:6]:
            values = dict(zip(names, row.split("|"), strict=False))
            step = values.pop("JobID", "job")
            fields[step] = " ".join(f"{k}={v}" for k, v in values.items() if v)
        return fields

    async def job_script(self, job_id: str) -> str:
        return await run(*self.prefix, "scontrol", "write", "batch_script", job_id, "-")

    async def node_state(self, node: str) -> dict[str, str]:
        out = await run(*self.prefix, "scontrol", "show", "node", node, "--oneliner")
        pairs = dict(token.split("=", 1) for token in out.split() if "=" in token)
        wanted = (
            "NodeName",
            "State",
            "Gres",
            "GresUsed",
            "CPULoad",
            "CPUTot",
            "RealMemory",
            "FreeMem",
            "Reason",
        )
        return {k: pairs[k] for k in wanted if k in pairs}


class Kubernetes:
    """Plain REST calls with the pod's own read-only service account."""

    ACCOUNT = Path("/var/run/secrets/kubernetes.io/serviceaccount")

    def __init__(self, client: httpx.AsyncClient, base_url: str = "https://kubernetes.default.svc") -> None:
        self.client = client
        self.base_url = base_url.rstrip("/")

    @classmethod
    def in_cluster(cls) -> Kubernetes:
        context = ssl.create_default_context(cafile=str(cls.ACCOUNT / "ca.crt"))

        async def add_token(request: httpx.Request) -> None:
            token = (cls.ACCOUNT / "token").read_text().strip()  # the kubelet rotates this file
            request.headers["Authorization"] = f"Bearer {token}"

        return cls(httpx.AsyncClient(verify=context, timeout=8, event_hooks={"request": [add_token]}))

    async def get_pod(self, namespace: str, pod: str) -> str:
        body = await get_json(self.client, f"{self.base_url}/api/v1/namespaces/{namespace}/pods/{pod}")
        return yaml.safe_dump(strip_pod(body), sort_keys=False, width=200)

    async def events(self, namespace: str, pod: str) -> list[str]:
        params = {"fieldSelector": f"involvedObject.name={pod}"}
        body = await get_json(self.client, f"{self.base_url}/api/v1/namespaces/{namespace}/events", params)
        return [
            f"{e.get('lastTimestamp')} {e.get('type')} {e.get('reason')} x{e.get('count', 1)}: {e.get('message')}"
            for e in body.get("items", [])
        ]

    async def logs(self, namespace: str, pod: str) -> str:
        url = f"{self.base_url}/api/v1/namespaces/{namespace}/pods/{pod}/log"
        try:
            response = await self.client.get(url, params={"tailLines": 400})
        except httpx.HTTPError as exc:
            raise Unavailable(type(exc).__name__) from exc
        if response.status_code >= 400:
            raise NotFound(f"HTTP {response.status_code}")
        return response.text


def strip_pod(body: dict[str, Any]) -> dict[str, Any]:
    """Keep what matters for triage. Environment values can be secrets, so only their names stay."""
    keep = ("name", "image", "command", "args", "resources", "volumeMounts")
    containers = [
        {k: c[k] for k in keep if k in c} | {"env": [e["name"] for e in c.get("env", [])]}
        for c in body["spec"].get("containers", [])
    ]
    spec = {k: body["spec"][k] for k in ("nodeName", "restartPolicy", "volumes") if k in body["spec"]}
    status = body.get("status", {})
    return {
        "metadata": {"name": body["metadata"]["name"], "labels": body["metadata"].get("labels", {})},
        "spec": spec | {"containers": containers},
        "status": {k: status[k] for k in ("phase", "reason", "message", "containerStatuses") if k in status},
    }


class LocalGit:
    def __init__(self, root: Path) -> None:
        self.root = root

    async def read_file(self, repo: str, ref: str, path: str) -> str:
        return await run("git", "-C", str(self.root / repo), "show", f"{ref}:{path}")

    async def diff(self, repo: str, ref_a: str, ref_b: str) -> str:
        return await run("git", "-C", str(self.root / repo), "diff", "--no-ext-diff", ref_a, ref_b, "--")


class FileEnv:
    """Versions written by the Slurm prolog (deploy/slurm/record-env.sh) as <job_id>.versions.json."""

    def __init__(self, root: Path) -> None:
        self.root = root

    async def versions(self, job_id: str) -> dict[str, str]:
        path = self.root / f"{job_id}.versions.json"
        if not path.is_file():
            raise NotFound(f"no versions were recorded for job {job_id}")
        return {str(k): str(v) for k, v in json.loads(path.read_text()).items()}
