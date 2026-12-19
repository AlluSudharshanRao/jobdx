"""Build and serve the MCP servers.

``CLUSTERMEDIC_FAKES=1`` replays the benchmark cases. Otherwise each server uses its real backend,
configured by environment variables listed in docs/PROJECT.md.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from pathlib import Path

import httpx
import uvicorn
from mcp.server import MCPServer

from clustermedic.config import ROOT
from clustermedic.db.store import Store
from clustermedic.kb.retrieval import KnowledgeBase
from mcp_servers import fakes, real, servers
from mcp_servers.actions import Recorder, actions_server

PORTS = {
    "logs": 9001,
    "prometheus": 9002,
    "nvml": 9003,
    "slurm": 9004,
    "k8s": 9005,
    "git": 9006,
    "env": 9007,
    "kb": 9008,
    "actions": 9010,
}


def fake_servers(kb: KnowledgeBase | None, cases: Path | None = None) -> dict[str, MCPServer]:
    """Every read-only server on recorded data, in this process. Used by tests and evaluation."""
    library = fakes.CaseLibrary(cases or ROOT / "bench" / "cases")
    built = {
        "logs": servers.logs_server(fakes.FakeLogs(library)),
        "prometheus": servers.prometheus_server(fakes.FakePrometheus(library)),
        "nvml": servers.nvml_server(fakes.FakeNvml(library)),
        "slurm": servers.slurm_server(fakes.FakeSlurm(library)),
        "k8s": servers.k8s_server(fakes.FakeK8s(library)),
        "git": servers.git_server(fakes.FakeGit(library)),
        "env": servers.env_server(fakes.FakeEnv(library)),
    }
    if kb:
        built["kb"] = servers.kb_server(kb)
    return built


def real_server(name: str) -> MCPServer:
    env = os.environ
    client = httpx.AsyncClient(timeout=8)
    logs = Path(env.get("CLUSTERMEDIC_LOG_ROOT", "/logs"))
    log_pattern = env.get("CLUSTERMEDIC_LOG_PATTERN", "*{job_id}*")
    prom_url = env.get("PROMETHEUS_URL", "http://prometheus:9090")
    agent_url = env.get("CLUSTERMEDIC_NODE_AGENT_URL", "http://{node}:9410")
    slurm_prefix = tuple(env.get("CLUSTERMEDIC_SLURM_PREFIX", "").split())
    repos = Path(env.get("CLUSTERMEDIC_REPO_ROOT", "/repos"))
    recorder = Recorder(Path(env.get("CLUSTERMEDIC_RECORDER_PATH", "var/actions.jsonl")))
    token = env.get("CLUSTERMEDIC_EXECUTOR_TOKEN", "")
    factories: dict[str, Callable[[], MCPServer]] = {
        "logs": lambda: servers.logs_server(real.FileLogs(logs, log_pattern)),
        "prometheus": lambda: servers.prometheus_server(real.Prometheus(prom_url, client)),
        "nvml": lambda: servers.nvml_server(real.NodeAgentNvml(client, agent_url)),
        "slurm": lambda: servers.slurm_server(real.Slurm(slurm_prefix)),
        "k8s": lambda: servers.k8s_server(real.Kubernetes.in_cluster()),
        "git": lambda: servers.git_server(real.LocalGit(repos)),
        "env": lambda: servers.env_server(real.FileEnv(logs)),
        "kb": lambda: servers.kb_server(KnowledgeBase(Store.from_url())),
        "actions": lambda: actions_server(recorder, token),
    }
    return factories[name]()


def build(name: str) -> MCPServer:
    if os.environ.get("CLUSTERMEDIC_FAKES") == "1" and name not in ("kb", "actions"):
        return fake_servers(None)[name]
    return real_server(name)


async def serve(names: list[str], host: str) -> None:
    """One port per server, so network policy can treat each of them separately."""
    running = []
    for name in names:
        app = build(name).streamable_http_app(stateless_http=True, json_response=True, host=host)
        config = uvicorn.Config(app, host=host, port=PORTS[name], log_level="warning")
        running.append(uvicorn.Server(config).serve())
    await asyncio.gather(*running)
