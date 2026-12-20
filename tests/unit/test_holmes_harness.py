"""The HolmesGPT baseline must get the same time to diagnose as our system, whatever its start-up costs."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx
import pytest

from bench.harness import holmes
from bench.harness.runner import CASES
from bench.harness.scoring import load_cases
from clustermedic.agents.runtime import render_incident
from clustermedic.config import BackendConfig
from clustermedic.gateway.client import Backend

PROGRAM = """
import json, sys, time
from pathlib import Path
here = Path(__file__).parent
time.sleep({start})
(here / "first-request").touch()
time.sleep({think})
output = Path(sys.argv[sys.argv.index("--json-output-file") + 1])
output.write_text(json.dumps({{"result": "ROOT_CAUSE_1: disk_full"}}))
"""


def stand_in(folder: Path, start: float, think: float) -> str:
    (folder / "program.py").write_text(PROGRAM.format(start=start, think=think), encoding="utf-8")
    if sys.platform == "win32":
        path = folder / "holmes.cmd"
        path.write_text(f'@"{sys.executable}" "{folder / "program.py"}" %*\n', encoding="utf-8")
    else:
        path = folder / "holmes"
        path.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{folder / "program.py"}" "$@"\n', encoding="utf-8")
        path.chmod(0o755)
    return str(path)


async def ask(folder: Path, binary: str, limit_s: float) -> str:
    began: list[float] = []

    def first_request() -> float | None:
        if not began and (folder / "first-request").exists():
            began.append(time.perf_counter())
        return began[0] if began else None

    case = load_cases(CASES, "smoke")[0]
    return await holmes.ask_holmes(
        binary, folder / "config.yaml", "m", case, "tag", "v3", 32768, limit_s, first_request
    )


async def test_slow_start_does_not_use_up_the_time_limit(tmp_path: Path) -> None:
    answer = await ask(tmp_path, stand_in(tmp_path, start=2.5, think=0.1), limit_s=2.0)
    assert holmes.to_categories(answer) == (["disk_full"], "named")


@pytest.mark.skipif(sys.platform == "win32", reason="ending a .cmd file leaves the program it started running")
async def test_stops_at_the_limit_after_the_first_request(tmp_path: Path) -> None:
    started = time.perf_counter()
    assert await ask(tmp_path, stand_in(tmp_path, start=0, think=8), limit_s=1.0) == ""
    assert time.perf_counter() - started < 7


@pytest.mark.skipif(sys.platform == "win32", reason="ending a .cmd file leaves the program it started running")
async def test_gives_up_when_the_program_never_calls_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(holmes, "START_LIMIT_S", 1.0)
    assert await ask(tmp_path, stand_in(tmp_path, start=8, think=0), limit_s=60) == ""


async def test_proxy_repeats_a_request_whose_connection_was_dropped() -> None:
    arrived = 0

    def model_server(_request: httpx.Request) -> httpx.Response:
        nonlocal arrived
        arrived += 1
        if arrived == 1:
            raise httpx.ReadError("connection closed")
        message = {"role": "assistant", "tool_calls": [{"id": "a"}, {"id": "b"}]}
        usage = {"prompt_tokens": 7, "completion_tokens": 3}
        return httpx.Response(200, json={"choices": [{"message": message}], "usage": usage})

    model = httpx.AsyncClient(transport=httpx.MockTransport(model_server))
    proxy = holmes.MeteringProxy(Backend("vllm", BackendConfig(base_url="http://model/v1"), model))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(proxy.app()), base_url="http://proxy") as client:
        reply = await client.post("/v1/chat/completions", json={}, headers={"Authorization": "Bearer OOM-01:0"})
    assert (reply.status_code, arrived) == (200, 2)
    counted = {"tokens_in": 7, "tokens_out": 3, "llm_calls": 1, "tool_calls": 2, "answered": 1}
    assert proxy.usage["OOM-01:0"] == counted


async def test_proxy_tells_a_refused_request_from_an_answer() -> None:
    """In the first trial on the cluster every request was refused, and the report said 0% correct."""
    refusal = httpx.Response(400, json={"error": "max_tokens=64000 cannot be greater than max_model_len=32768"})
    model = httpx.AsyncClient(transport=httpx.MockTransport(lambda _request: refusal))
    proxy = holmes.MeteringProxy(Backend("vllm", BackendConfig(base_url="http://model/v1"), model))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(proxy.app()), base_url="http://proxy") as client:
        await client.post("/v1/chat/completions", json={}, headers={"Authorization": "Bearer OOM-01:0"})
    assert proxy.usage["OOM-01:0"]["answered"] == 0
    assert "max_tokens=64000" in proxy.refused["OOM-01:0"]


def test_holmesgpt_reads_the_incident_in_the_same_words_as_our_agents() -> None:
    """It was once given "external_ref" where our agents read "job_id", and searched for the job by its name."""
    case = load_cases(CASES, "smoke")[0]
    assert render_incident(case.incident) in holmes.question(case, "v3")
    assert f"job_id: {case.incident.external_ref}" in holmes.question(case, "v3")
