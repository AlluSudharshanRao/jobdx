"""Break the running compose stack on purpose and check what happens to the incidents.

Run against a local stack: python tests/chaos/compose_chaos.py [worker|model|tools ...]
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from collections import Counter
from typing import Any

import httpx

from bench.harness.scoring import load_cases
from clustermedic.config import ROOT

DONE = {"AWAITING_APPROVAL", "ESCALATED", "CLOSED"}


def compose(*args: str, **env: str) -> str:
    command = ["docker", "compose", *args]
    done = subprocess.run(command, cwd=ROOT, env=os.environ | env, capture_output=True, text=True)  # noqa: S603
    if done.returncode:
        sys.exit(f"{' '.join(command)} failed: {done.stderr[-500:]}")
    return done.stdout


def client() -> httpx.Client:
    line = next(x for x in (ROOT / ".env").read_text().splitlines() if x.startswith("CLUSTERMEDIC_API_KEY="))
    key = line.partition("=")[2].strip("'")
    return httpx.Client(base_url="http://localhost:8080", headers={"X-API-Key": key}, timeout=20)


def submit(api: httpx.Client, count: int) -> list[str]:
    specs = [s for s in load_cases(ROOT / "bench" / "cases") if s.category != "unknown"]
    ids = []
    for i in range(count):
        body = specs[i % len(specs)].incident.model_dump(mode="json", exclude_none=True)
        reply = api.post("/v1/incidents", json=body, headers={"Idempotency-Key": f"chaos-{uuid.uuid4()}"})
        reply.raise_for_status()
        ids.append(reply.json()["id"])
    return ids


def wait(api: httpx.Client, ids: list[str], limit_s: float) -> dict[str, dict[str, Any]]:
    end = time.monotonic() + limit_s
    while time.monotonic() < end:
        rows = {r["id"]: r for r in api.get("/v1/incidents", params={"limit": 500}).json() if r["id"] in ids}
        if all(r["status"] in DONE for r in rows.values()):
            break
        time.sleep(0.5)
    return rows


def report(name: str, rows: dict[str, dict[str, Any]], began: float, **extra: Any) -> dict[str, Any]:
    out = {
        "experiment": name,
        "incidents": len(rows),
        "lost": sum(r["status"] not in DONE for r in rows.values()),
        "statuses": dict(Counter(r["status"] for r in rows.values())),
        "seconds": round(time.monotonic() - began, 1),
    } | extra
    print(json.dumps(out))
    return out


def worker_killed(api: httpx.Client) -> dict[str, Any]:
    """SIGKILL the only worker while it is busy, then start a new one."""
    compose("up", "-d", "--no-deps", "worker", CLUSTERMEDIC_VISIBILITY_MS="5000")
    time.sleep(2)
    began = time.monotonic()
    ids = submit(api, 8)
    while not any(
        r["status"] not in DONE | {"RECEIVED"} for r in api.get("/v1/incidents").json() if r["id"] in ids
    ):
        time.sleep(0.05)
    compose("kill", "-s", "SIGKILL", "worker")
    rows = {r["id"]: r for r in api.get("/v1/incidents").json() if r["id"] in ids}
    cut = [i for i, r in rows.items() if r["status"] not in DONE | {"RECEIVED"}]
    compose("up", "-d", "--no-deps", "worker", CLUSTERMEDIC_VISIBILITY_MS="5000")
    rows = wait(api, ids, 60)
    steps = [s["id"] for i in cut for s in api.get(f"/v1/incidents/{i}/timeline").json()["steps"]]
    reused = compose("logs", "worker").count('"event": "step_reused"')
    out = report(
        "worker_killed", rows, began, interrupted=len(cut), duplicate_steps=len(steps) - len(set(steps)),
        finished_steps_reused=reused,
    )  # fmt: skip
    assert (
        out["lost"] == 0
        and cut
        and set(out["statuses"])
        == {"AWAITING_APPROVAL", "ESCALATED"} - (set() if "ESCALATED" in out["statuses"] else {"ESCALATED"})
    )
    return out


def model_down(api: httpx.Client) -> dict[str, Any]:
    """With no model and no fallback, incidents must be escalated with a clear reason."""
    compose("stop", "-t", "1", "mock-llm")
    try:
        began = time.monotonic()
        rows = wait(api, submit(api, 4), 60)
        reasons = {str(r["escalation_reason"])[:60] for r in rows.values()}
        out = report("model_down", rows, began, reasons=sorted(reasons))
        assert out["statuses"] == {"ESCALATED": 4}
    finally:
        compose("start", "mock-llm")
    time.sleep(21)  # the circuit breaker's cooldown
    began = time.monotonic()
    healed = report("model_back", wait(api, submit(api, 2), 40), began)
    assert healed["statuses"] == {"AWAITING_APPROVAL": 2}, "the breaker must close again by itself"
    return out


def tools_frozen(api: httpx.Client) -> dict[str, Any]:
    """Frozen tool servers accept connections and never answer. Nothing can be read, so escalate."""
    compose("pause", "mcp")
    try:
        began = time.monotonic()
        rows = wait(api, submit(api, 2), 100)
        out = report("tools_frozen", rows, began, reason=next(iter(rows.values()))["escalation_reason"])
        assert out["statuses"] == {"ESCALATED": 2}
    finally:
        compose("unpause", "mcp")
    return out


EXPERIMENTS = {"worker": worker_killed, "model": model_down, "tools": tools_frozen}

if __name__ == "__main__":
    with client() as session:
        for chosen in sys.argv[1:] or EXPERIMENTS:
            EXPERIMENTS[chosen](session)
