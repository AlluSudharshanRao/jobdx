"""What every ClusterMedic MCP server has in common: the result shape, the size cap and tracing."""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable, Iterable
from typing import Any

from mcp.server import MCPServer, ServerRequestContext
from mcp.types import ToolAnnotations

from clustermedic.observability.tracing import span
from clustermedic.schemas import EvidenceKind, ToolData, ToolItem, ToolResult

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False)
SIZE_CAP = 8 * 1024
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/\[\]-]{0,199}$")


class NotFound(LookupError):
    """The thing asked for does not exist. That is an answer, not an outage."""


class Unavailable(RuntimeError):
    """The system behind this server did not respond."""


def safe_id(value: str) -> str:
    """Job, node and pod names reach command lines and URLs, so only a plain alphabet is allowed."""
    if not _SAFE_ID.match(value) or ".." in value:
        raise NotFound(f"not a valid identifier: {value[:60]!r}")
    return value


def respond(source_ref: str, items: Iterable[ToolItem], more: str | None = None) -> ToolResult:
    kept: list[ToolItem] = []
    size = 0
    truncated = False
    for item in items:
        size += len(item.text.encode()) + len(item.ref)
        if size > SIZE_CAP:
            truncated = True
            break
        kept.append(item)
    return ToolResult(
        ok=True,
        data=ToolData(items=kept, truncated=truncated, more=more if truncated else None),
        source_ref=source_ref,
    )


def split_lines(text: str) -> list[str]:
    """Split on newlines only, so line numbers match editors and ``sed``.

    ``str.splitlines`` also breaks on the carriage returns that progress bars print. For such a line
    we keep what a terminal would show: the text after the last carriage return.
    """
    return [line.rstrip("\r").rsplit("\r", 1)[-1] for line in text.split("\n")]


def lines_as_items(prefix: str, text: str, kind: EvidenceKind, first: int = 1) -> list[ToolItem]:
    return [
        ToolItem(ref=f"{prefix}#L{n}", kind=kind, text=line)
        for n, line in enumerate(split_lines(text), start=first)
        if line.strip()
    ]


async def guarded(work: Awaitable[ToolResult]) -> ToolResult:
    """Turn expected failures into contract errors. The prefix tells agents what kind it was."""
    try:
        return await work
    except NotFound as exc:
        return ToolResult(ok=False, error=f"not_found: {exc}")
    except Unavailable as exc:
        return ToolResult(ok=False, error=f"unavailable: {exc}")


async def trace_calls(
    ctx: ServerRequestContext[Any, Any], call_next: Callable[[ServerRequestContext[Any, Any]], Awaitable[Any]]
) -> Any:
    """Continue the caller's trace, carried in the request's ``_meta``."""
    if ctx.method != "tools/call":
        return await call_next(ctx)
    meta: Any = ctx.meta or {}
    name = str((ctx.params or {}).get("name", "unknown"))
    with span(f"mcp.server {name}", {"mcp.tool.name": name}, parent=meta.get("traceparent")):
        return await call_next(ctx)


def new_server(name: str, purpose: str) -> MCPServer:
    server = MCPServer(name, instructions=purpose, log_level="ERROR")
    server.middleware.append(trace_calls)
    return server
