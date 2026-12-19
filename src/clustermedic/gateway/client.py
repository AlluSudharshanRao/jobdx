"""Model gateway: one async interface in front of every OpenAI-compatible backend."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import random
import time
from collections.abc import Callable
from typing import Any, Protocol, Self

import httpx
from opentelemetry.trace import SpanKind
from pydantic import BaseModel

from clustermedic.config import BackendConfig, GatewayConfig, ModelConfig
from clustermedic.core.breaker import CircuitBreaker, CircuitOpen
from clustermedic.observability import metrics
from clustermedic.observability.energy import Share, UsageMeter, http_reader, no_energy
from clustermedic.observability.logging import log
from clustermedic.observability.tracing import span

Message = dict[str, str]


class GatewayError(RuntimeError):
    """No backend could answer. ``code`` is an HTTP status, 'timeout', 'connect' or 'circuit_open'."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


class ReplayMiss(GatewayError):
    """Replay-only mode was asked for a call that was never recorded."""


class LLMReply(BaseModel):
    text: str
    model_id: str
    backend: str
    tokens_in: int
    tokens_out: int
    tokens_cached: int = 0
    latency_s: float
    cost_usd: float | None = None
    energy_j: float | None = None
    fallback: bool = False
    from_cache: bool = False


class ResponseLog(Protocol):
    async def get_llm_response(self, key: str) -> dict[str, Any] | None: ...
    async def put_llm_response(self, key: str, model: str, response: dict[str, Any]) -> None: ...


class _Transient(Exception):
    def __init__(self, code: str, retry_after: float | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after


class Backend:
    """Connection, limits, health and metering for one model server."""

    def __init__(self, name: str, config: BackendConfig, client: httpx.AsyncClient) -> None:
        self.name = name
        self.config = config
        self.client = client
        self.breaker = CircuitBreaker(f"model:{name}", threshold=5, cooldown_s=20.0)
        self.slots = asyncio.Semaphore(config.max_concurrency)
        reader = http_reader(config.energy_url, client) if config.energy_url else no_energy
        self.meter = UsageMeter(read_energy=reader)

    async def post(self, body: dict[str, Any], timeout_s: float) -> dict[str, Any]:
        headers = {}
        if self.config.api_key_env and (key := os.environ.get(self.config.api_key_env)):
            headers["Authorization"] = f"Bearer {key}"
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        try:
            # httpx timeouts are per phase; asyncio.timeout bounds the whole call.
            async with asyncio.timeout(timeout_s):
                response = await self.client.post(url, json=body, headers=headers, timeout=timeout_s)
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise _Transient("timeout") from exc
        except httpx.TransportError as exc:
            raise _Transient("connect") from exc
        if response.status_code == 429 or response.status_code >= 500:
            raise _Transient(str(response.status_code), _retry_after(response))
        if response.status_code >= 400:
            raise GatewayError(
                f"{self.name} rejected the request: {response.text[:300]}", str(response.status_code)
            )
        data: dict[str, Any] = response.json()
        return data


class ModelGateway:
    def __init__(
        self,
        config: GatewayConfig,
        recorder: ResponseLog | None = None,
        client: httpx.AsyncClient | None = None,
        sleep: Callable[[float], Any] = asyncio.sleep,
    ) -> None:
        self.config = config
        self.recorder = recorder
        self._sleep = sleep
        self._client = client or httpx.AsyncClient()
        self.backends = {n: Backend(n, b, self._client) for n, b in config.backends.items()}

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.close()

    def model_for(self, role: str) -> str:
        return self.config.routes.get(role, self.config.routes["default"])

    async def complete(
        self,
        role: str,
        messages: list[Message],
        schema_name: str,
        schema: dict[str, Any],
        group: str = "",
        timeout_s: float | None = None,
    ) -> LLMReply:
        primary = self.model_for(role)
        order = [primary]
        if self.config.fallback and self.config.fallback != primary:
            order.append(self.config.fallback)

        error: GatewayError | None = None
        for i, alias in enumerate(order):
            model = self.config.models[alias]
            body = self._body(model, messages, schema_name, schema)
            key = cache_key(model, body)
            cached = await self._from_cache(key, model)
            if cached:
                return cached
            try:
                reply = await self._call(model, body, group, timeout_s)
            except GatewayError as exc:
                error = exc
                if i + 1 < len(order):
                    log.warning("llm_fallback", model=model.model_id, code=exc.code, to=order[i + 1])
                continue
            reply.fallback = i > 0
            if self.recorder:
                await self.recorder.put_llm_response(key, model.model_id, reply.model_dump())
            return reply
        assert error is not None  # noqa: S101 - order is never empty
        raise error

    async def _from_cache(self, key: str, model: ModelConfig) -> LLMReply | None:
        if self.config.cache == "off" or self.recorder is None:
            return None
        hit = await self.recorder.get_llm_response(key)
        if hit:
            return LLMReply.model_validate(hit | {"from_cache": True})
        if self.config.cache == "replay_only":
            raise ReplayMiss(f"no recorded response for {model.model_id} ({key[:12]})", "replay_miss")
        return None

    def _body(
        self, model: ModelConfig, messages: list[Message], schema_name: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        strict = self.config.backends[model.backend].strict_schema
        return {
            "model": model.model_id,
            "messages": messages,
            "temperature": self.config.temperature,
            "seed": self.config.seed,
            "max_tokens": self.config.max_output_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": schema_name, "schema": schema, "strict": strict},
            },
        }

    async def _call(
        self, model: ModelConfig, body: dict[str, Any], group: str, timeout_s: float | None
    ) -> LLMReply:
        backend = self.backends[model.backend]
        limit = min(backend.config.timeout_s, timeout_s or backend.config.timeout_s)
        last = _Transient("unknown")
        for attempt in range(self.config.max_attempts):
            try:
                backend.breaker.before_call()
            except CircuitOpen as exc:
                raise GatewayError(str(exc), "circuit_open") from exc
            try:
                reply = await self._attempt(backend, model, body, group, limit)
            except _Transient as exc:
                backend.breaker.failure()
                metrics.LLM_ERRORS.labels(model.model_id, exc.code).inc()
                last = exc
                if attempt + 1 < self.config.max_attempts:
                    await self._sleep(self._backoff(attempt, exc.retry_after))
                continue
            except GatewayError as exc:  # our request was bad; the server itself is healthy
                backend.breaker.success()
                metrics.LLM_ERRORS.labels(model.model_id, exc.code).inc()
                raise
            except BaseException:
                backend.breaker.release()
                raise
            backend.breaker.success()
            return reply
        raise GatewayError(f"{backend.name} failed after retries: {last.code}", last.code)

    async def _attempt(
        self, backend: Backend, model: ModelConfig, body: dict[str, Any], group: str, limit: float
    ) -> LLMReply:
        attributes = {
            "gen_ai.operation.name": "chat",
            "gen_ai.provider.name": backend.config.kind,
            "gen_ai.request.model": model.model_id,
            "gen_ai.request.temperature": self.config.temperature,
            "gen_ai.request.max_tokens": self.config.max_output_tokens,
            "clustermedic.prompt_hash": _digest(body["messages"])[:16],
        }
        async with backend.slots:  # queueing here is not GPU time, so the meter starts after it
            with span(f"chat {model.model_id}", attributes, kind=SpanKind.CLIENT) as current:
                request_id = await backend.meter.start(group)
                started = time.perf_counter()
                tokens_out = 0
                try:
                    data = await backend.post(body, limit)
                    usage = data.get("usage") or {}
                    tokens_out = int(usage.get("completion_tokens") or 0)
                finally:
                    latency = time.perf_counter() - started
                    await backend.meter.stop(request_id, tokens_out)
                tokens_in = int(usage.get("prompt_tokens") or 0)
                details = usage.get("prompt_tokens_details") or {}
                share = backend.meter.share(request_id=request_id)
                reply = LLMReply(
                    text=data["choices"][0]["message"].get("content") or "",
                    model_id=model.model_id,
                    backend=backend.name,
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    tokens_cached=int(details.get("cached_tokens") or 0),
                    latency_s=latency,
                    cost_usd=cost_usd(backend.config, tokens_in, tokens_out, share),
                    energy_j=share.energy_j,
                )
                current.set_attribute("gen_ai.usage.input_tokens", tokens_in)
                current.set_attribute("gen_ai.usage.output_tokens", tokens_out)
                if reply.energy_j is not None:
                    current.set_attribute("clustermedic.energy_j", reply.energy_j)
        metrics.LLM_DURATION.labels(model.model_id).observe(latency)
        metrics.LLM_TOKENS.labels(model.model_id, "input").inc(tokens_in)
        metrics.LLM_TOKENS.labels(model.model_id, "output").inc(tokens_out)
        metrics.COST.inc(reply.cost_usd or 0.0)
        metrics.ENERGY.inc(reply.energy_j or 0.0)
        return reply

    def _backoff(self, attempt: int, retry_after: float | None) -> float:
        ceiling = self.config.backoff_base_s * 2**attempt
        jittered = random.uniform(ceiling / 2, ceiling)
        return min(max(jittered, retry_after or 0.0), 10.0)

    def incident_energy(self, group: str) -> float | None:
        """Final joules for an incident, once its neighbours' token rates are known too."""
        shares = [b.meter.share(group=group) for b in self.backends.values()]
        used = [s for s in shares if s.gpu_seconds > 0]
        if not used or any(s.energy_j is None for s in used):
            return None
        return sum(s.energy_j or 0.0 for s in used)

    def forget(self, group: str) -> None:
        for backend in self.backends.values():
            backend.meter.forget(group)


def cost_usd(config: BackendConfig, tokens_in: int, tokens_out: int, share: Share) -> float | None:
    """Self-served: attributed GPU seconds at the GPU's hourly price. Hosted: the token price."""
    if config.gpu_hourly_usd is not None:
        return share.gpu_seconds * config.gpu_hourly_usd / 3600.0
    if config.usd_per_mtok_in is not None and config.usd_per_mtok_out is not None:
        return (tokens_in * config.usd_per_mtok_in + tokens_out * config.usd_per_mtok_out) / 1e6
    return None


def cache_key(model: ModelConfig, body: dict[str, Any]) -> str:
    return _digest({"revision": model.revision, "body": body})


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _retry_after(response: httpx.Response) -> float | None:
    try:
        return float(response.headers["retry-after"])
    except (KeyError, ValueError):
        return None
