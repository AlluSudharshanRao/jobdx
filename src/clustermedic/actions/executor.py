"""Executes approved actions. Runs as its own process with its own identity.

It never retries. An action is claimed with a compare-and-set before it starts; if the process
dies in the middle, the outcome is unknown, so the action is marked failed for a person to check.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import socket
from typing import Any
from uuid import UUID

from mcp.server import MCPServer

from clustermedic.actions.catalog import CATALOG, validate_params
from clustermedic.core.queue import Delivery, RedisQueue
from clustermedic.core.state import State
from clustermedic.db.store import StaleWorker, Store
from clustermedic.observability.logging import log
from clustermedic.observability.tracing import span, traceparent
from clustermedic.schemas import IncidentIn, ToolResult
from clustermedic.tools.toolbox import connect

ACTION_STREAM = "clustermedic:actions"
ACTOR = "executor"


class Executor:
    def __init__(
        self, store: Store, server: str | MCPServer, token: str | None = None, timeout_s: float = 30.0
    ) -> None:
        self.store = store
        self.server = server
        self.token = token if token is not None else os.environ.get("CLUSTERMEDIC_EXECUTOR_TOKEN", "")
        self.timeout_s = timeout_s

    async def execute(self, row_id: UUID) -> str:
        row = await self.store.get_action(row_id)
        if row is None:
            raise LookupError(f"no action {row_id}")
        incident_row = await self.store.get_incident(row.incident_id)
        assert incident_row is not None  # noqa: S101 - foreign key
        # The database, not the queue message, decides whether this was approved.
        approvals = {a.approver for a in await self.store.approvals(row_id)}
        if len(approvals) < row.approvals_needed:
            await self.store.audit(ACTOR, "action.refused", str(row_id), {"reason": "not enough approvals"})
            return "refused"
        if not await self.store.claim_action(row_id, "approved", "executing"):
            return "skipped"  # duplicate delivery
        await self._move(row.incident_id, State.EXECUTING)
        try:
            incident = IncidentIn.model_validate(incident_row.payload_json)
            params = validate_params(row.action_id, row.params_json, incident)
        except ValueError as exc:
            result = ToolResult(ok=False, error=str(exc))
        else:
            result = await self._call(row.action_id, params, row_id, incident_row.traceparent)
        status = "executed" if result.ok else "failed"
        await self.store.finish_action(row_id, ACTOR, status, result.model_dump(mode="json"))
        await self._settle(row.incident_id)
        return status

    async def rollback(self, row_id: UUID) -> str:
        row = await self.store.get_action(row_id)
        if row is None or not row.reversible:
            return "refused"
        if not await self.store.claim_action(row_id, "executed", "executing"):
            return "skipped"
        result = await self._call(f"rollback_{row.action_id}", dict(row.params_json), row_id, None)
        status = "rolled_back" if result.ok else "failed"
        await self.store.finish_action(row_id, ACTOR, status, result.model_dump(mode="json"))
        return status

    async def _call(self, tool: str, params: dict[str, Any], row_id: UUID, parent: str | None) -> ToolResult:
        args = params | {"idempotency_key": str(row_id)}
        with span(f"execute_action {tool}", {"clustermedic.action_row": str(row_id)}, parent=parent):
            meta: Any = {"executor_token": self.token}
            if trace := traceparent():
                meta["traceparent"] = trace
            try:
                async with asyncio.timeout(self.timeout_s), connect(self.server) as client:
                    raw = await client.call_tool(tool, args, meta=meta)
            except Exception as exc:
                return ToolResult(ok=False, error=f"outcome unknown: {type(exc).__name__}; check by hand")
        if raw.is_error or raw.structured_content is None:
            return ToolResult(ok=False, error=" ".join(getattr(c, "text", "") for c in raw.content)[:400])
        return ToolResult.model_validate(raw.structured_content)

    async def _settle(self, incident_id: UUID) -> None:
        """Close the incident when nothing is left to decide or run."""
        statuses = {a.status for a in await self.store.list_actions(incident_id)}
        if statuses & {"proposed", "approved", "executing"}:
            await self._move(incident_id, State.AWAITING_APPROVAL)
        elif "failed" in statuses:
            await self._move(incident_id, State.ESCALATED)
        else:
            await self._move(incident_id, State.CLOSED)

    async def _move(self, incident_id: UUID, target: State) -> None:
        for _ in range(5):  # another action on the same incident may be settling right now
            row = await self.store.get_incident(incident_id)
            if row is None or row.status in (target, State.CLOSED, State.ESCALATED):
                return
            with contextlib.suppress(StaleWorker):
                await self.store.move(incident_id, target)
                return

    async def fail_interrupted(self, older_than_s: float = 300) -> int:
        stuck = await self.store.stuck_actions("executing", older_than_s)
        for row_id in stuck:
            detail = {"ok": False, "error": "executor stopped mid-action; outcome unknown, check by hand"}
            await self.store.finish_action(row_id, ACTOR, "failed", detail)
            row = await self.store.get_action(row_id)
            if row:
                await self._settle(row.incident_id)
        return len(stuck)


async def serve(queue: RedisQueue, executor: Executor, stop: asyncio.Event) -> None:
    await queue.setup()
    consumer = f"{socket.gethostname()}-{os.getpid()}"
    while not stop.is_set():
        try:
            delivery = await queue.receive(consumer)
            if delivery:
                await handle(queue, executor, delivery)
            else:
                await executor.fail_interrupted()
        except Exception as exc:
            log.exception("executor_error", error=str(exc))
            await asyncio.sleep(1)


async def handle(queue: RedisQueue, executor: Executor, delivery: Delivery) -> str:
    row_id = UUID(delivery.payload["action_row_id"])
    run = executor.rollback if delivery.payload.get("op") == "rollback" else executor.execute
    status = await run(row_id)
    await queue.ack(delivery.message_id)
    log.info("action_handled", action_row_id=str(row_id), status=status)
    return status


ROLLBACKS = {f"rollback_{name}": spec.rollback for name, spec in CATALOG.items()}
