"""The only way an agent touches the environment.

A toolbox is created per agent step. It enforces, in our code rather than in a prompt: which
tools the agent may call, the job it may look at, budgets, timeouts, redaction and the size cap.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import mcp
from mcp.server import MCPServer
from opentelemetry.trace import SpanKind

from clustermedic.core.breaker import CircuitBreaker, CircuitOpen
from clustermedic.core.budget import AgentAllowance
from clustermedic.observability import metrics
from clustermedic.observability.tracing import span, traceparent
from clustermedic.schemas import ToolData, ToolItem, ToolResult
from clustermedic.security.redaction import redact

READ_ONLY_SERVERS = frozenset({"logs", "prometheus", "nvml", "slurm", "k8s", "git", "env", "kb"})
MAX_RESULT_BYTES = 8 * 1024
# We run both ends, so the protocol version is agreed in advance. Negotiating it would cost a
# round trip on every call.
MCP_PROTOCOL = "2026-07-28"


def connect(target: str | MCPServer) -> mcp.Client:
    """A client for one call. The SDK's own output check would list the server's tools again each
    time, and ``ToolResult.model_validate`` already does that job."""
    return mcp.Client(target, mode=MCP_PROTOCOL, validate_tool_results=False)


@dataclass(frozen=True)
class ToolSpec:
    server: str
    name: str
    description: str
    input_schema: dict[str, Any]

    @property
    def qualified(self) -> str:
        return f"{self.server}.{self.name}"

    def signature(self) -> str:
        required = set(self.input_schema.get("required", []))
        parts = []
        for name, prop in self.input_schema.get("properties", {}).items():
            kind = prop.get("type") or "any"
            parts.append(f"{name}: {kind}" + ("" if name in required else f" = {json.dumps(prop.get('default'))}"))
        return f"{self.qualified}({', '.join(parts)}): {self.description}"


class ToolTransport(Protocol):
    async def list_tools(self) -> list[ToolSpec]: ...
    async def call(self, server: str, tool: str, args: dict[str, Any], timeout_s: float) -> ToolResult: ...


class McpTransport:
    """Talks to one MCP server per system. Targets are URLs, or in-process servers for tests and eval."""

    def __init__(self, targets: Mapping[str, str | MCPServer]) -> None:
        self.targets = dict(targets)
        self._specs: list[ToolSpec] | None = None
        self._listing = asyncio.Lock()  # parallel specialists must share one listing
        self.breakers = {name: CircuitBreaker(f"mcp:{name}", threshold=3, cooldown_s=20.0) for name in targets}

    async def list_tools(self) -> list[ToolSpec]:
        async with self._listing:
            if self._specs is not None:
                return self._specs
            found = await asyncio.gather(*(self._list(n) for n in self.targets), return_exceptions=True)
            specs = [spec for result in found if not isinstance(result, BaseException) for spec in result]
            if not any(isinstance(result, BaseException) for result in found):
                self._specs = specs
            return specs  # if a server was down: work with the rest and ask again next time

    async def _list(self, server: str) -> list[ToolSpec]:
        async with asyncio.timeout(5), connect(self.targets[server]) as client:
            listed = await client.list_tools()
        return [ToolSpec(server, t.name, t.description or "", t.input_schema) for t in listed.tools]

    async def call(self, server: str, tool: str, args: dict[str, Any], timeout_s: float) -> ToolResult:
        breaker = self.breakers[server]
        try:
            breaker.before_call()
        except CircuitOpen as exc:
            return ToolResult(ok=False, error=f"unavailable: {exc}")
        parent = traceparent()
        meta: Any = {"traceparent": parent} if parent else None
        try:
            async with asyncio.timeout(timeout_s), connect(self.targets[server]) as client:
                raw = await client.call_tool(tool, args, meta=meta)
        except TimeoutError:
            breaker.failure()
            return ToolResult(ok=False, error=f"unavailable: {server} timed out after {timeout_s:g}s")
        except Exception as exc:  # any transport failure means the same thing to an agent
            breaker.failure()
            return ToolResult(ok=False, error=f"unavailable: {server} failed ({type(_root(exc)).__name__})")
        except BaseException:
            breaker.release()
            raise
        breaker.success()
        if raw.is_error or raw.structured_content is None:
            text = " ".join(getattr(c, "text", "") for c in raw.content)
            return ToolResult(ok=False, error=f"invalid: {text[:400]}")
        return ToolResult.model_validate(raw.structured_content)


@dataclass
class CallRecord:
    server: str
    tool: str
    args: dict[str, Any]
    result: ToolResult
    latency_ms: float


@dataclass(frozen=True)
class Scope:
    """What an incident's agents may look at. Missing arguments are filled from here."""

    job_id: str
    node: str | None = None
    namespace: str | None = None
    pod: str | None = None
    repo: str | None = None
    repo_ref: str | None = None

    def apply(self, spec: ToolSpec, args: dict[str, Any]) -> dict[str, Any] | str:
        """Return completed arguments, or an error message if they leave the incident's scope."""
        properties = spec.input_schema.get("properties", {})
        unknown = set(args) - set(properties)
        if unknown:
            return f"unknown arguments {sorted(unknown)}; allowed: {sorted(properties)}"
        out = dict(args)
        pinned = {
            "job_id": self.job_id,
            "namespace": self.namespace,
            "pod": self.pod,
            "repo": self.repo,
        }
        for name, value in pinned.items():
            if name in properties and value is not None:
                if out.get(name) not in (None, "", value):
                    return f"{name}={out[name]!r} is outside this incident; use {value!r}"
                out[name] = value
        for name, value in {"node": self.node, "ref": self.repo_ref}.items():
            if name in properties and value is not None and not out.get(name):
                out[name] = value
        return out


@dataclass
class Toolbox:
    transport: ToolTransport
    scope: Scope
    allowance: AgentAllowance
    allowed: frozenset[str]  # "server.tool" names
    timeout_s: float = 10.0
    records: list[CallRecord] = field(default_factory=list)

    def __post_init__(self) -> None:
        writes = {name for name in self.allowed if name.split(".")[0] not in READ_ONLY_SERVERS}
        if writes:
            raise PermissionError(f"agents may not be given write tools: {sorted(writes)}")

    async def specs(self) -> list[ToolSpec]:
        return [s for s in await self.transport.list_tools() if s.qualified in self.allowed]

    async def call(self, qualified: str, args: dict[str, Any]) -> CallRecord:
        server, _, tool = qualified.partition(".")
        spec = next((s for s in await self.specs() if s.qualified == qualified), None)
        if qualified not in self.allowed:
            names = ", ".join(sorted(self.allowed))
            return self._record(
                server, tool, args, ToolResult(ok=False, error=f"denied: allowed tools are {names}")
            )
        if spec is None:
            return self._record(server, tool, args, ToolResult(ok=False, error=f"unavailable: {server} is down"))
        scoped = self.scope.apply(spec, args)
        if isinstance(scoped, str):
            return self._record(server, tool, args, ToolResult(ok=False, error=f"denied: {scoped}"))

        self.allowance.take_tool_call()
        started = time.perf_counter()
        attributes = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": qualified}
        with span(f"execute_tool {qualified}", attributes, kind=SpanKind.CLIENT) as current:
            result = sanitize(await self.transport.call(server, tool, scoped, self.timeout_s))
            current.set_attribute("clustermedic.tool.ok", result.ok)
        return self._record(server, tool, scoped, result, (time.perf_counter() - started) * 1000)

    def _record(
        self, server: str, tool: str, args: dict[str, Any], result: ToolResult, latency_ms: float = 0.0
    ) -> CallRecord:
        known = f"{server}.{tool}" in self.allowed  # keep model-invented names out of metric labels
        metrics.TOOL_CALLS.labels(server if known else "other", tool if known else "other", str(result.ok)).inc()
        record = CallRecord(server, tool, args, result, latency_ms)
        self.records.append(record)
        return record


def sanitize(result: ToolResult, limit: int = MAX_RESULT_BYTES) -> ToolResult:
    """Redact, then enforce the size cap again on our side; a server may not have."""
    if result.data is None:
        return result.model_copy(update={"error": redact(result.error) if result.error else None})
    items: list[ToolItem] = []
    size = 0
    truncated = result.data.truncated
    for item in result.data.items:
        clean = item.model_copy(update={"text": redact(item.text)[:1000]})
        size += len(clean.text.encode()) + len(clean.ref)
        if size > limit:
            truncated = True
            break
        items.append(clean)
    return result.model_copy(update={"data": ToolData(items=items, truncated=truncated, more=result.data.more)})


def degraded_servers(records: Sequence[CallRecord]) -> set[str]:
    """Servers we could not reach. 'not found' is an answer, not an outage."""
    return {r.server for r in records if not r.result.ok and (r.result.error or "").startswith("unavailable")}


def _root(exc: BaseException) -> BaseException:
    while isinstance(exc, BaseExceptionGroup):
        exc = exc.exceptions[0]
    return exc
