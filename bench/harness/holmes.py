"""HolmesGPT baseline: same cases, same model, same read-only data, same scoring.

HolmesGPT runs as its own command-line program in its own virtual environment. It reads the cases
through the same fake MCP servers, over HTTP. Its model calls pass through a small proxy that meters
tokens, time and energy with the code ClusterMedic uses, so both systems are measured alike.

Run: python -m bench.harness.holmes --holmes <path to holmes> --eval-config configs/eval/vllm.yaml
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import socket
import tempfile
import time
from collections import defaultdict
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import uvicorn
import yaml
from fastapi import FastAPI, Request, Response

from bench.harness import report
from bench.harness.runner import CASES, EvalRun, git_sha
from bench.harness.scoring import CaseResult, CaseSpec, is_correct, load_cases
from clustermedic.agents.runtime import render_incident
from clustermedic.config import ROOT, AppConfig, load_config, load_prompt
from clustermedic.db.store import Store
from clustermedic.gateway.client import Backend, cost_usd
from clustermedic.kb.retrieval import KnowledgeBase
from clustermedic.schemas import RootCause
from mcp_servers.launch import PORTS, fake_servers

PROXY_PORT = 8199
START_LIMIT_S = 600.0  # only for loading the program, which takes over a minute from a network disk
# Every toolset that HolmesGPT 0.50.0 ships. They would inspect the machine the benchmark runs on, and
# one of them is a shell, which must not be available to a model that reads untrusted logs.
BUILT_IN_TOOLSETS = [
    "aks/core",
    "aks/node-health",
    "argocd/core",
    "bash",
    "cilium/core",
    "hubble/observability",
    "confluence",
    "connectivity_check",
    "coralogix",
    "core_investigation",
    "crossplane/core",
    "datadog/general",
    "datadog/logs",
    "datadog/metrics",
    "datadog/traces",
    "docker/core",
    "elasticsearch/cluster",
    "elasticsearch/data",
    "grafana/dashboards",
    "grafana/loki",
    "grafana/tempo",
    "helm/core",
    "http",
    "inspektor-gadget/node",
    "inspektor-gadget/tcpdump",
    "internet",
    "kafka/admin",
    "kubernetes/core",
    "kubernetes/kube-prometheus-stack",
    "kubernetes/live-metrics",
    "kubernetes/logs",
    "kubevela/core",
    "MongoDBAtlas",
    "newrelic",
    "notion",
    "oauth-token-refresh",
    "openshift/core",
    "openshift/live-metrics",
    "openshift/logs",
    "openshift/security",
    "opensearch/query_assist",
    "prometheus/metrics",
    "rabbitmq/core",
    "robusta",
    "runbook",
    "servicenow/tables",
    "skills",
    "slab",
    "victorialogs",
]
SERVERS = [name for name in PORTS if name != "actions"]

# Used only when the answer does not name a category. First match in the text wins.
RUBRIC: list[tuple[RootCause, str]] = [
    (RootCause.GPU_HARDWARE_FAULT, r"\bxid\b|\becc\b|fallen off the bus|hardware (?:fault|failure)"),
    (RootCause.CUDA_DRIVER_MISMATCH, r"driver (?:is )?too old|driver version|upgrade the (?:nvidia )?driver"),
    (RootCause.LIBRARY_ABI_MISMATCH, r"\babi\b|undefined symbol|binary incompatib"),
    (RootCause.VLLM_KV_CACHE_EXHAUSTED, r"kv[- ]cache"),
    (RootCause.DISK_FULL, r"disk (?:is )?full|no space left|out of (?:disk )?space"),
    (RootCause.BAD_PARALLELISM_CONFIG, r"tensor[-_ ]parallel"),
    (RootCause.PERMISSION_OR_PATH, r"permission denied|no such file|(?:wrong|missing) path"),
    (RootCause.DATA_SOURCE_UNREACHABLE, r"unreachable|name resolution|dns"),
    (RootCause.POWER_OR_THERMAL_THROTTLING, r"throttl|power cap|overheat"),
    (RootCause.DATALOADER_STALL, r"data ?loader (?:worker|timed|stall)|shared memory"),
    (RootCause.CPU_BOUND_INPUT_PIPELINE, r"cpu[- ]bound|cpu bottleneck"),
    (RootCause.CUDA_OOM_SEQ_LEN, r"sequence length|gradient checkpointing"),
    (RootCause.CUDA_OOM_BATCH, r"batch size|out of memory"),
    (RootCause.NCCL_TIMEOUT, r"\bnccl\b|collective"),
]


def question(spec: CaseSpec, prompts_version: str) -> str:
    """Give HolmesGPT the incident in the same words, and the same list of categories, that our agents see."""
    shared = (
        load_prompt("supervisor_plan", prompts_version).split("Root cause categories:", 1)[1].split("\n\n", 1)[0]
    )
    return (
        f"Find the root cause of this incident.\n{render_incident(spec.incident)}\n"
        'Every Prometheus query needs the label job_id, for example {job_id="123"}.\n\n'
        f"Root cause categories:{shared}\n\n"
        "End your answer with exactly three lines, most likely first:\n"
        "ROOT_CAUSE_1: <category>\nROOT_CAUSE_2: <category>\nROOT_CAUSE_3: <category>"
    )


def to_categories(text: str) -> tuple[list[str], str]:
    """Map a free-text answer to categories. Returns (best first, how it was mapped)."""
    known = {c.value for c in RootCause}
    named = [m.lower() for m in re.findall(r"ROOT_CAUSE_\d\W+(\w+)", text)]
    chosen = list(dict.fromkeys(c for c in named if c in known))
    if chosen:
        return chosen[:3], "named"
    mentioned = [m for m in re.findall(r"[a-z]+(?:_[a-z]+)+", text.lower()) if m in known]
    if mentioned:
        return list(dict.fromkeys(mentioned))[:3], "mentioned"
    hits = [(m.start(), c.value) for c, pattern in RUBRIC if (m := re.search(pattern, text, re.I))]
    if hits:
        return list(dict.fromkeys(c for _at, c in sorted(hits)))[:3], "rubric"
    return [RootCause.UNKNOWN.value], "none"


class MeteringProxy:
    """Forwards chat completions and charges them to the case named in the API key."""

    def __init__(self, backend: Backend) -> None:
        self.backend = backend
        self.usage: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.active: dict[str, tuple[float, float]] = {}  # first request and last reply, per case
        self.refused: dict[str, str] = {}  # the last error of the model server, per case
        self.tools_offered: set[str] = set()

    async def context_window(self) -> int:
        reply = await self.backend.client.get(self.backend.config.base_url.rstrip("/") + "/models")
        return int(reply.raise_for_status().json()["data"][0]["max_model_len"])

    async def forward(self, body: bytes) -> httpx.Response:
        """Repeat a request whose connection was dropped. Our own gateway does this for our agents."""
        config = self.backend.config
        url = config.base_url.rstrip("/") + "/chat/completions"
        key = os.environ.get(config.api_key_env or "", "none")
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
        for attempts_left in (2, 1, 0):
            try:
                return await self.backend.client.post(url, content=body, headers=headers, timeout=180)
            except (httpx.NetworkError, httpx.RemoteProtocolError):
                if not attempts_left:
                    raise
        raise AssertionError("unreachable")

    def app(self) -> FastAPI:
        app = FastAPI()

        @app.post("/v1/chat/completions")
        async def chat(request: Request) -> Response:
            case = request.headers.get("authorization", "").removeprefix("Bearer ")
            body = await request.body()
            self.tools_offered |= {t["function"]["name"] for t in json.loads(body).get("tools") or []}
            first, _last = self.active.setdefault(case, (time.perf_counter(), 0.0))
            async with self.backend.slots:
                started = await self.backend.meter.start(case)
                tokens_out = 0
                try:
                    reply = await self.forward(body)
                    if reply.status_code == 200:
                        data = reply.json()
                        usage = data.get("usage") or {}
                        message = (data.get("choices") or [{}])[0].get("message") or {}
                        self.usage[case]["tool_calls"] += len(message.get("tool_calls") or [])
                        tokens_out = int(usage.get("completion_tokens") or 0)
                        self.usage[case]["tokens_in"] += int(usage.get("prompt_tokens") or 0)
                        self.usage[case]["tokens_out"] += tokens_out
                        self.usage[case]["answered"] += 1
                    else:
                        self.refused[case] = reply.text[:500]
                    self.usage[case]["llm_calls"] += 1
                finally:
                    await self.backend.meter.stop(started, tokens_out)
                    self.active[case] = (first, time.perf_counter())
            return Response(reply.content, reply.status_code, media_type="application/json")

        return app


def holmes_config() -> dict[str, Any]:
    """Only our MCP servers: every built-in toolset would look at this machine, not at the case."""
    servers = {
        name: {
            "description": f"{name} data for the job under investigation",
            "config": {"mode": "streamable-http", "url": f"http://127.0.0.1:{PORTS[name]}/mcp"},
            "enabled": True,
        }
        for name in SERVERS
    }
    return {"mcp_servers": servers, "toolsets": {name: {"enabled": False} for name in BUILT_IN_TOOLSETS}}


async def ask_holmes(
    binary: str,
    config: Path,
    model: str,
    spec: CaseSpec,
    tag: str,
    prompts_version: str,
    context_window: int,
    limit_s: float,
    first_request: Callable[[], float | None],
) -> str:
    """Returns the answer, or nothing after ``limit_s``, counted from the first model request."""
    folder = Path(tempfile.mkdtemp(prefix="holmes-"))
    prompt, output = folder / "prompt.txt", folder / "out.json"
    prompt.write_text(question(spec, prompts_version), encoding="utf-8")
    env = os.environ | {
        "OPENAI_API_BASE": f"http://127.0.0.1:{PROXY_PORT}/v1",
        "OPENAI_API_KEY": tag,
        "HOME": str(folder),  # no user configuration, no cached toolset state
        "USERPROFILE": str(folder),
        "PYTHONUTF8": "1",
        "TEMPERATURE": "0",
        "ENABLED_SCHEDULED_PROMPTS": "false",
        "LITELLM_LOCAL_MODEL_COST_MAP": "True",  # do not fetch a price list from the internet at every start
        # HolmesGPT does not know self-served models. It would assume a window of 200,000 tokens and ask for answers
        # of 64,000, which the server refuses. The share for the answer is HolmesGPT's own 12%.
        "OVERRIDE_MAX_CONTENT_SIZE": str(context_window),
        "OVERRIDE_MAX_OUTPUT_TOKEN": str(context_window * 12 // 100),
    }
    process = await asyncio.create_subprocess_exec(
        binary, "ask", "--prompt-file", str(prompt), "--model", f"openai/{model}", "--config", str(config),
        "--json-output-file", str(output), "--no-interactive", "--no-echo", "--max-steps", "25",
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        env=env,
    )  # fmt: skip
    launched = time.perf_counter()
    finished = asyncio.create_task(process.communicate())
    while not (await asyncio.wait({finished}, timeout=0.5))[0]:
        begun = first_request()
        since, allowed = (launched, START_LIMIT_S) if begun is None else (begun, limit_s)
        if time.perf_counter() - since > allowed:
            process.kill()
            finished.cancel()  # a child of the program may still hold the output open
            await process.wait()
            return ""
    printed, _ = finished.result()
    if output.exists():
        answer = json.loads(output.read_text(encoding="utf-8")).get("result")
        if answer:
            return str(answer)
    return printed.decode(errors="replace")


def port_is_free(port: int) -> bool:
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


async def run(args: argparse.Namespace) -> EvalRun:
    config: AppConfig = load_config(args.eval_config)
    model = config.gateway.models[config.gateway.routes["default"]]
    client = httpx.AsyncClient(limits=httpx.Limits(max_connections=64))
    backend = Backend(model.backend, config.gateway.backends[model.backend], client)
    proxy = MeteringProxy(backend)
    started = datetime.now(UTC)
    root = CASES.with_name("cases_hard") if args.hard else CASES
    cases = load_cases(root, args.cases)
    slots = asyncio.Semaphore(args.concurrency)

    taken = [port for port in [*PORTS.values(), PROXY_PORT] if not port_is_free(port)]
    if taken:  # on a shared node, another user's server would otherwise receive our requests
        raise SystemExit(f"ports already in use on this machine: {taken}")
    async with Store.temporary() as store:
        kb = KnowledgeBase(store)
        await kb.load_runbooks(ROOT / "docs" / "runbooks")
        apps = [
            (server.streamable_http_app(stateless_http=True, json_response=True), PORTS[name])
            for name, server in fake_servers(kb, root).items()
        ]
        services = [
            uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
            for app, port in [*apps, (proxy.app(), PROXY_PORT)]
        ]
        tasks = [asyncio.create_task(s.serve()) for s in services]
        while not all(s.started for s in services):  # noqa: ASYNC110 - uvicorn offers no event
            await asyncio.sleep(0.05)
        window = await proxy.context_window()
        config_path = Path(tempfile.mkdtemp(prefix="holmes-")) / "config.yaml"
        config_path.write_text(yaml.safe_dump(holmes_config()), encoding="utf-8")

        async def one(spec: CaseSpec, repeat: int) -> CaseResult:
            tag = f"{spec.id}:{repeat}"
            async with slots:
                limit = config.budgets.wall_clock_s
                text = await ask_holmes(
                    args.holmes,
                    config_path,
                    model.model_id,
                    spec,
                    tag,
                    config.prompts_version,
                    window,
                    limit,
                    lambda: proxy.active.get(tag, (None,))[0],
                )
            # A request that the model server refused is an error in this setup. It is not a wrong diagnosis.
            answered = proxy.usage[tag]["answered"] > 0
            if not answered and not any(u["answered"] for u in proxy.usage.values()):
                raise RuntimeError(
                    f"the model answered nothing for {tag}: {proxy.refused.get(tag) or text[-2000:]}"
                )
            top3, how = to_categories(text)
            top1_ok, top3_ok = is_correct(spec, top3[0], top3)
            # From the first model request to the last reply: the command's slow start is not diagnosis.
            first, last = proxy.active.get(tag, (0.0, limit))
            used, share = proxy.usage[tag], backend.meter.share(group=tag)
            return CaseResult(
                case_id=spec.id,
                repeat=repeat,
                expected=spec.category,
                predicted=top3[0],
                top3=top3,
                confidence=0.0,
                status="NO_REPLY" if not answered else "ANSWERED" if text else "TIMEOUT",
                correct_top1=top1_ok,
                correct_top3=top3_ok,
                latency_s=last - first if text else limit,
                llm_calls=used["llm_calls"],
                tool_calls=used["tool_calls"],
                tokens_in=used["tokens_in"],
                tokens_out=used["tokens_out"],
                cost_usd=cost_usd(backend.config, used["tokens_in"], used["tokens_out"], share),
                energy_j=share.energy_j,
                note=f"mapping: {how}. {' '.join(text.split())[-400:]}",
            )

        try:
            results = await asyncio.gather(*(one(c, r) for r in range(args.repeats) for c in cases))
        finally:
            for s in services:
                s.should_exit = True
            with suppress(Exception):
                await asyncio.gather(*tasks)
            await client.aclose()

    return EvalRun(
        run_id=f"{started:%Y%m%d-%H%M%S}-holmesgpt-{'hard-' if args.hard else ''}{config.config_hash()[:6]}",
        system=f"holmesgpt {args.version}",
        config_name=args.eval_config.stem,
        config_hash=config.config_hash(),
        git_sha=git_sha(),
        started_at=started.isoformat(timespec="seconds"),
        models={"default": f"{model.model_id}@{model.revision or 'unpinned'}"},
        backend_kinds=[backend.config.kind],
        prompt_hashes={},
        cases=f"hard cases ({args.cases})" if args.hard else args.cases,
        repeats=args.repeats,
        concurrency=args.concurrency,
        environment={
            "tools_offered": sorted(proxy.tools_offered),
            "max_steps": 25,
            "context_window": window,
            "refused_by_the_model_server": proxy.refused,
        },
        config=config.model_dump(mode="json"),
        results=list(results),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holmes", required=True, help="path to the holmes executable")
    parser.add_argument("--version", default="0.50.0")
    parser.add_argument("--eval-config", type=Path, default=ROOT / "configs" / "eval" / "vllm.yaml")
    parser.add_argument("--cases", default="all")
    parser.add_argument("--hard", action="store_true", help="use the harder cases in bench/cases_hard")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    result = asyncio.run(run(args))
    print(report.markdown(result))
    print(f"report: {report.write(result, args.out)}")


if __name__ == "__main__":
    main()
