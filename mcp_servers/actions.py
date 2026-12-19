"""The write server. Only the executor holds its token, and agents have no route to it at all."""

from __future__ import annotations

import hmac
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.types import ToolAnnotations

from clustermedic.actions.catalog import CATALOG
from clustermedic.schemas import ToolResult
from mcp_servers.contract import new_server

WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True)


class ActionBackend(Protocol):
    async def perform(self, action: str, params: dict[str, Any], idempotency_key: str) -> str: ...


class Recorder:
    """Records what would have been done and changes nothing. Repeats of a key are ignored."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.performed: dict[tuple[str, str], dict[str, Any]] = {}

    async def perform(self, action: str, params: dict[str, Any], idempotency_key: str) -> str:
        key = (action, idempotency_key)
        if key in self.performed:
            return "already recorded"
        entry = {
            "at": datetime.now(UTC).isoformat(),
            "action": action,
            "params": params,
            "key": idempotency_key,
        }
        self.performed[key] = entry
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        return "recorded"


def actions_server(backend: ActionBackend, token: str) -> MCPServer:
    """Refuses to start without a token: an open write server is worse than none."""
    if not token:
        raise ValueError("CLUSTERMEDIC_EXECUTOR_TOKEN must be set for the actions server")
    server = new_server("actions", "Gated write actions, for the executor only.")

    async def perform(ctx: Context[Any, Any], action: str, params: dict[str, Any], key: str) -> ToolResult:
        meta: Any = ctx.request_context.meta or {}
        if not hmac.compare_digest(str(meta.get("executor_token", "")).encode(), token.encode()):
            return ToolResult(ok=False, error="denied: caller is not the executor")
        spec = CATALOG[action.removeprefix("rollback_")]
        clean = spec.params.model_validate(params).model_dump(exclude_none=True)
        detail = await backend.perform(action, clean, key)
        return ToolResult(ok=True, source_ref=f"action:{action}:{key}:{detail}")

    def register(prefix: str, verb: str) -> None:

        @server.tool(name=f"{prefix}requeue_with", annotations=WRITE, description=f"{verb} requeue_with")
        async def requeue_with(
            ctx: Context[Any, Any],
            job_id: str,
            overrides: dict[str, Any],
            idempotency_key: str,
        ) -> ToolResult:
            params = {"job_id": job_id, "overrides": overrides}
            return await perform(ctx, f"{prefix}requeue_with", params, idempotency_key)

        @server.tool(name=f"{prefix}scale_down", annotations=WRITE, description=f"{verb} scale_down")
        async def scale_down(
            ctx: Context[Any, Any], job_id: str, replicas: int, idempotency_key: str
        ) -> ToolResult:
            return await perform(
                ctx, f"{prefix}scale_down", {"job_id": job_id, "replicas": replicas}, idempotency_key
            )

        @server.tool(name=f"{prefix}drain_node", annotations=WRITE, description=f"{verb} drain_node")
        async def drain_node(ctx: Context[Any, Any], node: str, reason: str, idempotency_key: str) -> ToolResult:
            return await perform(ctx, f"{prefix}drain_node", {"node": node, "reason": reason}, idempotency_key)

        @server.tool(name=f"{prefix}open_ticket", annotations=WRITE, description=f"{verb} open_ticket")
        async def open_ticket(
            ctx: Context[Any, Any],
            job_id: str,
            title: str,
            idempotency_key: str,
            body: str = "",
        ) -> ToolResult:
            params = {"job_id": job_id, "title": title, "body": body}
            return await perform(ctx, f"{prefix}open_ticket", params, idempotency_key)

    register("", "Perform")
    register("rollback_", "Undo")
    return server
