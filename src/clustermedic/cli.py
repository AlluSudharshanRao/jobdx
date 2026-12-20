"""Command line: run each service, submit incidents, evaluate and replay."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import secrets
import signal
import sys
import time
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
from redis.asyncio import Redis

from clustermedic.config import ROOT, load_config
from clustermedic.core.queue import RedisQueue
from clustermedic.db.store import Store
from clustermedic.observability.logging import setup_logging
from clustermedic.observability.tracing import setup_tracing
from clustermedic.security.authz import KeyRing, hash_key

DEMO_CASES = "OOM-01,PWR-01,UNK-01"


def redis_queue(**kwargs: Any) -> RedisQueue:
    url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    return RedisQueue(Redis.from_url(url), **kwargs)


def action_queue() -> RedisQueue:
    from clustermedic.actions.executor import ACTION_STREAM

    return redis_queue(stream=ACTION_STREAM, group="executors", max_attempts=1)


def stop_event() -> asyncio.Event:
    """SIGTERM finishes the current step's checkpoint cycle instead of cutting it off."""
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):  # Windows
            loop.add_signal_handler(sig, stop.set)
    return stop


# ------------------------------------------------------------------------ services
def serve_api(args: argparse.Namespace) -> None:
    import uvicorn

    from clustermedic.api.app import Services, create_app

    setup_tracing("clustermedic-api")
    secret = os.environ.get("CLUSTERMEDIC_SESSION_SECRET")
    if not secret:
        sys.exit("CLUSTERMEDIC_SESSION_SECRET is not set. See .env.example.")
    services = Services(
        store=Store.from_url(),
        incidents=redis_queue(),
        actions=action_queue(),
        config=load_config(args.config),
        keys=KeyRing.from_env(),
        session_secret=secret,
        requests_per_minute=int(os.environ.get("CLUSTERMEDIC_RATE_LIMIT", "120")),
        secure_cookies=os.environ.get("CLUSTERMEDIC_SECURE_COOKIES") == "1",
    )
    uvicorn.run(create_app(services), host=args.host, port=args.port, log_level="warning")


async def run_worker(args: argparse.Namespace) -> None:
    from prometheus_client import start_http_server

    from clustermedic.core.orchestrator import Orchestrator
    from clustermedic.core.worker import Worker
    from clustermedic.gateway.client import ModelGateway
    from clustermedic.tools.toolbox import McpTransport

    setup_tracing("clustermedic-worker")
    config = load_config(args.config)
    store = Store.from_url()
    gateway = ModelGateway(config.gateway, recorder=store)
    orchestrator = Orchestrator(store, gateway, McpTransport(config.mcp_servers), config)
    start_http_server(args.metrics_port)
    visibility = int(os.environ.get("CLUSTERMEDIC_VISIBILITY_MS", "60000"))
    queue = redis_queue(visibility_ms=visibility)
    await Worker(queue, store, orchestrator, config.worker_concurrency).run(stop_event())
    await gateway.close()


async def run_executor(_args: argparse.Namespace) -> None:
    from clustermedic.actions.executor import Executor, serve

    setup_tracing("clustermedic-executor")
    url = os.environ.get("CLUSTERMEDIC_ACTIONS_URL", "http://localhost:9010/mcp")
    await serve(action_queue(), Executor(Store.from_url(), url), stop_event())


async def watch_k8s(args: argparse.Namespace) -> None:
    from clustermedic.api.k8s_watch import watch
    from mcp_servers.real import Kubernetes

    cluster = Kubernetes.in_cluster()
    url = os.environ.get("CLUSTERMEDIC_URL", "http://localhost:8080")
    headers = {"X-API-Key": os.environ.get("CLUSTERMEDIC_API_KEY", "")}
    async with cluster.client, httpx.AsyncClient(base_url=url, headers=headers, timeout=10) as api:
        await watch(cluster.client, api, cluster.base_url, args.selector, args.interval, stop_event())


def serve_mcp(args: argparse.Namespace) -> None:
    from mcp_servers.launch import PORTS, serve

    setup_tracing("clustermedic-mcp")
    names = [n for n in PORTS if n != "actions"] if args.servers == ["all"] else args.servers
    asyncio.run(serve(names, args.host))


def serve_mock(args: argparse.Namespace) -> None:
    import uvicorn

    from bench.mock_llm import create_app

    uvicorn.run(create_app(), host=args.host, port=args.port, log_level="warning")


def serve_node_agent(args: argparse.Namespace) -> None:
    import uvicorn

    from mcp_servers.node_agent import create_app

    uvicorn.run(create_app(), host=args.host, port=args.port, log_level="warning")


def migrate(_args: argparse.Namespace) -> None:
    from alembic import command
    from alembic.config import Config

    from clustermedic.kb.retrieval import KnowledgeBase

    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "db" / "migrations"))
    command.upgrade(config, "head")

    async def seed() -> int:
        store = Store.from_url()
        count = await KnowledgeBase(store).load_runbooks(ROOT / "docs" / "runbooks")
        await store.close()
        return count

    print(f"schema is up to date; {asyncio.run(seed())} runbook sections loaded")


# -------------------------------------------------------------------------- client
def api_client() -> httpx.Client:
    url = os.environ.get("CLUSTERMEDIC_URL", "http://localhost:8080")
    return httpx.Client(
        base_url=url, headers={"X-API-Key": os.environ.get("CLUSTERMEDIC_API_KEY", "")}, timeout=10
    )


def submit(args: argparse.Namespace) -> None:
    body = {"source": args.source, "external_ref": args.job, "title": args.title, "node": args.node}
    with api_client() as client:
        response = client.post("/v1/incidents", json={k: v for k, v in body.items() if v})
        print(response.status_code, response.text)


def demo(args: argparse.Namespace) -> None:
    """Submit benchmark cases to a running stack and wait for the diagnoses."""
    from bench.harness.scoring import load_cases

    finished = {"AWAITING_APPROVAL", "ESCALATED", "CLOSED"}
    with api_client() as client:
        ids = {}
        run = secrets.token_hex(4)  # so that a second demo investigates again
        for spec in load_cases(ROOT / "bench" / "cases", args.cases):
            response = client.post(
                "/v1/incidents",
                json=spec.incident.model_dump(mode="json", exclude_none=True),
                headers={"Idempotency-Key": f"demo-{run}-{spec.id}"},
            )
            response.raise_for_status()
            ids[spec.id] = (response.json()["id"], spec.category)
        deadline = time.monotonic() + args.timeout
        waiting = dict(ids)
        while waiting and time.monotonic() < deadline:
            time.sleep(0.5)
            for case_id, (incident_id, expected) in list(waiting.items()):
                body = client.get(f"/v1/incidents/{incident_id}").json()
                if body["status"] in finished:
                    d = body["diagnosis"]
                    print(
                        f"{case_id:8} {body['status']:18} predicted {d['category']} "
                        f"({d['confidence']:.0%}), expected {expected}"
                    )
                    print(f"         {client.base_url}/incidents/{incident_id}")
                    del waiting[case_id]
    if waiting:
        sys.exit(f"still running after {args.timeout}s: {', '.join(waiting)}")


def keygen(args: argparse.Namespace) -> None:
    """Print a new API key, and the entry that goes in CLUSTERMEDIC_API_KEYS. The key is shown once."""
    key = secrets.token_urlsafe(32)
    print(f"key:   {key}")
    print(f"entry: {json.dumps({hash_key(key): {'name': args.name, 'role': args.role}})}")


# ---------------------------------------------------------------------- evaluation
def evaluate(args: argparse.Namespace) -> None:
    from bench.harness import report
    from bench.harness.runner import run_eval, save_to_database

    async def go() -> None:
        root = ROOT / "bench" / ("cases_hard" if args.hard else "cases")
        run = await run_eval(
            args.eval_config, args.cases, args.repeats, args.concurrency, args.record, root, args.transcripts
        )
        if args.hard:  # a run on other cases must not be mistaken for one on the 31
            run.run_id = run.run_id.replace(run.config_name, f"hard-{run.config_name}", 1)
            run.cases = f"hard cases ({args.cases})"
        store = Store.from_url(args.database) if args.database else None
        if store:
            if not store.is_postgres:
                await store.create_all()
            await save_to_database(run, store)
            await store.close()
        path = report.write(run, args.out)
        print(report.markdown(run))
        print(f"report: {path}")
        if args.baseline:
            problems = report.check_baseline(run, args.baseline)
            if problems:
                sys.exit("regression gate failed: " + "; ".join(problems))
            print("regression gate passed")

    asyncio.run(go())


def compare(args: argparse.Namespace) -> None:
    from bench.harness.report import compare as build

    print(build(args.runs, args.cases))


def replay(args: argparse.Namespace) -> None:
    from clustermedic.core.replay import replay as run
    from clustermedic.tools.toolbox import McpTransport
    from mcp_servers.launch import fake_servers

    async def go() -> bool:
        from clustermedic.kb.retrieval import KnowledgeBase

        store = Store.from_url()
        # Only the tool schemas are read from these servers. Results come from the recording.
        specs = McpTransport(fake_servers(KnowledgeBase(store)))
        report = await run(store, args.incident, load_config(args.config), specs, live_llm=args.live_llm)
        await store.close()
        print(report.model_dump_json(indent=2))
        return report.same

    if not asyncio.run(go()):
        sys.exit("the replay differs from the original run")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="clustermedic", description=__doc__)
    root.add_argument("--config", help="app config YAML (default: CLUSTERMEDIC_CONFIG or configs/app.yaml)")
    sub = root.add_subparsers(required=True, metavar="command")

    def add(name: str, func: Any, text: str, port: int | None = None) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text)
        p.set_defaults(func=func)
        if port is not None:
            p.add_argument("--host", default="127.0.0.1")
            p.add_argument("--port", type=int, default=port)
        return p

    add("api", serve_api, "run the REST API and web UI", 8080)
    add("worker", run_worker, "run a worker").add_argument("--metrics-port", type=int, default=9100)
    add("executor", run_executor, "run the action executor")
    p = add("watch-k8s", watch_k8s, "report failing pods as incidents (runs inside a cluster)")
    p.add_argument("--selector", default="", help="only pods with these labels")
    p.add_argument("--interval", type=float, default=15)
    p = add("mcp", serve_mcp, "run MCP servers by name, or all read-only ones")
    p.add_argument("servers", nargs="+")
    p.add_argument("--host", default="127.0.0.1")
    add("mock-llm", serve_mock, "run the mock model server", 8100)
    add("node-agent", serve_node_agent, "run the GPU node agent", 9410)
    add("migrate", migrate, "create or upgrade the database and load runbooks")

    p = add("submit", submit, "submit an incident")
    p.add_argument("job")
    p.add_argument("title")
    p.add_argument("--source", default="api")
    p.add_argument("--node")
    p = add("demo", demo, "submit benchmark cases to a running stack")
    p.add_argument("--cases", default=DEMO_CASES)
    p.add_argument("--timeout", type=float, default=120)
    p = add("keygen", keygen, "create an API key")
    p.add_argument("name")
    p.add_argument("role", choices=["ingest", "viewer", "approver", "admin"])

    p = add("eval", evaluate, "run the benchmark")
    p.add_argument(
        "--cases", default="all", help="all, study, held_back, a tag such as smoke or live, or case IDs"
    )
    p.add_argument("--eval-config", type=Path, default=ROOT / "configs" / "eval" / "default.yaml")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--concurrency", type=int, default=4)
    p.add_argument("--out", type=Path, default=ROOT / "reports")
    p.add_argument("--database", help="also store results in this database URL")
    p.add_argument("--baseline", type=Path, help="fail if accuracy is below this file")
    p.add_argument("--record", type=Path, help="write model responses for the mock LLM to replay")
    p.add_argument("--transcripts", type=Path, help="also write every prompt and answer to this file")
    p.add_argument("--hard", action="store_true", help="use the harder cases in bench/cases_hard")
    p = add("compare", compare, "compare eval runs side by side")
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--cases", default="all", help="all, study, held_back, or case IDs")
    p = add("replay", replay, "re-run a past incident offline from its recording")
    p.add_argument("incident", type=UUID)
    p.add_argument("--live-llm", action="store_true", help="send unrecorded calls to the model")
    return root


def main(argv: list[str] | None = None) -> None:
    args = parser().parse_args(argv)
    # An evaluation prints a report; a log line per step would bury it.
    quiet = args.func in (evaluate, replay, demo)
    setup_logging(os.environ.get("LOG_LEVEL", "WARNING" if quiet else "INFO"))
    if asyncio.iscoroutinefunction(args.func):
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(args.func(args))
    else:
        args.func(args)


if __name__ == "__main__":
    main()
