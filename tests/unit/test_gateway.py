from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx
import pytest

from clustermedic.config import BackendConfig, GatewayConfig, ModelConfig
from clustermedic.db.store import Store
from clustermedic.gateway.client import GatewayError, ModelGateway, ReplayMiss
from tests.conftest import no_sleep

MESSAGES = [{"role": "user", "content": "hi"}]


def ok(text: str = "{}", tokens: int = 10) -> httpx.Response:
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": tokens,
        "prompt_tokens_details": {"cached_tokens": 600},
    }
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": usage})


def gateway(handler: Any, recorder: Any = None, **changes: Any) -> ModelGateway:
    config = GatewayConfig(
        backends={
            "vllm": BackendConfig(base_url="http://vllm/v1", gpu_hourly_usd=3.6),
            "hosted": BackendConfig(
                base_url="http://hosted/v1", kind="hosted", usd_per_mtok_in=1.0, usd_per_mtok_out=2.0
            ),
        },
        models={
            "small": ModelConfig(backend="vllm", model_id="small"),
            "large": ModelConfig(backend="vllm", model_id="large"),
            "api": ModelConfig(backend="hosted", model_id="api"),
        },
        routes={"default": "large", "log": "small"},
        **changes,
    )
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ModelGateway(config, recorder=recorder, client=client, sleep=no_sleep)


async def call(g: ModelGateway, role: str = "verifier", **kwargs: Any) -> Any:
    return await g.complete(role, MESSAGES, "X", {"type": "object"}, **kwargs)


async def test_routes_by_role_and_meters_tokens() -> None:
    g = gateway(lambda r: ok())
    assert (await call(g, "log")).model_id == "small"
    reply = await call(g)
    assert (reply.model_id, reply.tokens_in, reply.tokens_out, reply.tokens_cached) == (
        "large",
        1000,
        10,
        600,
    )
    assert reply.cost_usd == pytest.approx(reply.latency_s * 3.6 / 3600, rel=0.5)
    assert reply.energy_j is None, "unknown energy must not be reported as zero"


async def test_retries_transient_errors_only() -> None:
    answers = [httpx.Response(429, headers={"retry-after": "1"}), httpx.Response(503), ok()]
    assert (await call(gateway(lambda r: answers.pop(0)))).text == "{}"
    count = [0]

    def bad_request(_r: httpx.Request) -> httpx.Response:
        count[0] += 1
        return httpx.Response(400, text="bad schema")

    with pytest.raises(GatewayError) as caught:
        await call(gateway(bad_request))
    assert (caught.value.code, count[0]) == ("400", 1)


async def test_falls_back_and_flags_it_then_stops_calling_the_dead_backend() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.host)
        if request.url.host == "vllm":
            raise httpx.ConnectError("down")
        return ok()

    g = gateway(handler, fallback="api")
    first = await call(g)
    assert first.fallback and first.backend == "hosted"
    assert first.cost_usd == pytest.approx((1000 * 1 + 10 * 2) / 1e6)
    await call(g)
    assert g.backends["vllm"].breaker.state == "open"
    before = calls.count("vllm")
    await call(g)
    assert calls.count("vllm") == before, "an open circuit must not be called"


async def test_timeout_is_a_gateway_error() -> None:
    async def slow(_r: httpx.Request) -> httpx.Response:
        await asyncio.sleep(5)
        return ok()

    started = time.perf_counter()
    with pytest.raises(GatewayError) as caught:
        await call(gateway(slow, max_attempts=2), timeout_s=0.05)
    assert caught.value.code == "timeout" and time.perf_counter() - started < 2


async def test_concurrency_is_limited() -> None:
    active, peak = 0, 0

    async def handler(_r: httpx.Request) -> httpx.Response:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.01)
        active -= 1
        return ok()

    g = gateway(handler)
    g.backends["vllm"].slots = asyncio.Semaphore(3)
    await asyncio.gather(*(call(g) for _ in range(12)))
    assert peak == 3


async def test_responses_are_recorded_and_replayed(store: Store) -> None:
    await call(gateway(lambda r: ok('{"a": 1}'), store))

    def never(_r: httpx.Request) -> httpx.Response:
        raise AssertionError("replay must not call a model")

    g = gateway(never, store, cache="replay_only")
    reply = await call(g)
    assert reply.text == '{"a": 1}' and reply.from_cache
    with pytest.raises(ReplayMiss):
        await g.complete("verifier", [{"role": "user", "content": "new"}], "X", {"type": "object"})
