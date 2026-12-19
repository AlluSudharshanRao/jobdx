"""Submit N incidents at once to a running stack and check that none is lost.

Plain asyncio instead of Locust: the question is what happens to every incident afterwards, not how
many requests per second the API takes.

Run: python tests/load/load_test.py --incidents 50
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from collections import Counter
from pathlib import Path

import httpx

from bench.harness.report import percentile
from bench.harness.scoring import load_cases
from clustermedic.config import ROOT

DONE = {"AWAITING_APPROVAL", "ESCALATED", "CLOSED"}


def api_key() -> str:
    if key := os.environ.get("CLUSTERMEDIC_API_KEY"):
        return key
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("CLUSTERMEDIC_API_KEY="):
            return line.partition("=")[2].strip("'")
    sys.exit("set CLUSTERMEDIC_API_KEY")


async def main(args: argparse.Namespace) -> None:
    specs = load_cases(ROOT / "bench" / "cases")
    run = uuid.uuid4().hex[:8]
    started: dict[str, float] = {}
    expected: dict[str, str] = {}
    finished: dict[str, tuple[float, str, str]] = {}
    throttled = 0
    peak = 0
    headers = {"X-API-Key": api_key()}
    async with httpx.AsyncClient(base_url=args.url, headers=headers, timeout=30) as client:

        async def submit(i: int) -> None:
            nonlocal throttled
            spec = specs[i % len(specs)]
            body = spec.incident.model_dump(mode="json", exclude_none=True)
            while True:
                key = {"Idempotency-Key": f"load-{run}-{i}"}
                response = await client.post("/v1/incidents", json=body, headers=key)
                if response.status_code != 429:
                    break
                throttled += 1
                await asyncio.sleep(float(response.headers.get("retry-after", "1")))
            response.raise_for_status()
            incident_id = response.json()["id"]
            started[incident_id], expected[incident_id] = time.perf_counter(), spec.category

        begin = time.perf_counter()
        await asyncio.gather(*(submit(i) for i in range(args.incidents)))
        submitted = time.perf_counter() - begin
        while len(finished) < args.incidents and time.perf_counter() - begin < args.timeout:
            rows = (await client.get("/v1/incidents", params={"limit": 500})).json()
            for row in rows:
                if row["id"] in started and row["id"] not in finished and row["status"] in DONE:
                    seconds = time.perf_counter() - started[row["id"]]
                    finished[row["id"]] = (seconds, row["status"], row["diagnosis"]["category"])
            metrics = (await client.get("/metrics")).text
            depth = next(line for line in metrics.splitlines() if line.startswith("queue_depth "))
            peak = max(peak, int(float(depth.split()[1])))
            await asyncio.sleep(0.5)
        total = time.perf_counter() - begin

    seconds = [f[0] for f in finished.values()]
    result = {
        "incidents": args.incidents,
        "finished": len(finished),
        "lost": args.incidents - len(finished),
        "statuses": dict(Counter(f[1] for f in finished.values())),
        "diagnosis_matches_label": sum(f[2] == expected[i] for i, f in finished.items()),
        "submit_all_s": round(submitted, 2),
        "total_s": round(total, 2),
        "incidents_per_minute": round(60 * len(finished) / total, 1),
        "received_to_diagnosed_p50_s": round(percentile(seconds, 0.5), 2) if seconds else None,
        "received_to_diagnosed_p95_s": round(percentile(seconds, 0.95), 2) if seconds else None,
        "peak_queue_depth": peak,
        "http_429": throttled,
    }
    print(json.dumps(result, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")  # noqa: ASYNC240
    if result["lost"]:
        sys.exit("incidents were lost")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--incidents", type=int, default=50)
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--out")
    asyncio.run(main(parser.parse_args()))
