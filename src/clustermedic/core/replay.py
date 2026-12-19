"""Run a past incident again, offline, from its recorded tool results and model responses."""

from __future__ import annotations

import json
from collections import defaultdict, deque
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from clustermedic.config import AppConfig
from clustermedic.core.orchestrator import Context, Orchestrator
from clustermedic.db.store import Store
from clustermedic.gateway.client import ModelGateway
from clustermedic.schemas import IncidentIn, ToolResult
from clustermedic.tools.toolbox import ToolSpec, ToolTransport


class RecordedTools:
    """Answers tool calls from the incident's own log. Asks nothing of the real environment."""

    def __init__(self, timeline: dict[str, Any], specs: ToolTransport) -> None:
        self._specs = specs
        self._results: dict[str, deque[ToolResult]] = defaultdict(deque)
        for step in timeline["steps"]:
            for call in step["tool_calls"]:
                key = self._key(call["server"], call["tool"], call["args_json"])
                self._results[key].append(ToolResult.model_validate(call["result_json"]))

    @staticmethod
    def _key(server: str, tool: str, args: dict[str, Any]) -> str:
        return json.dumps([server, tool, args], sort_keys=True)

    async def list_tools(self) -> list[ToolSpec]:
        return await self._specs.list_tools()

    async def call(self, server: str, tool: str, args: dict[str, Any], timeout_s: float) -> ToolResult:
        results = self._results.get(self._key(server, tool, args))
        if not results:
            return ToolResult(ok=False, error="unavailable: this call was not recorded")
        return results.popleft() if len(results) > 1 else results[0]


class ReplayReport(BaseModel):
    same: bool
    original: dict[str, Any]
    replayed: dict[str, Any]


def _essence(ctx: Context) -> dict[str, Any]:
    d = ctx.diagnosis
    return {
        "escalation_reason": ctx.escalation_reason,
        "category": d.category if d else None,
        "confidence": d.confidence if d else None,
        "evidence": sorted(str(i) for i in d.evidence_ids) if d else [],
        "llm_calls": ctx.usage.llm_calls,
        "tool_calls": ctx.usage.tool_calls,
    }


async def replay(
    source: Store, incident_id: UUID, config: AppConfig, specs: ToolTransport, *, live_llm: bool = False
) -> ReplayReport:
    """With ``live_llm``, calls that were not recorded go to the model: use it to test a new prompt."""
    row = await source.get_incident(incident_id)
    if row is None:
        raise LookupError(f"no incident {incident_id}")
    tools = RecordedTools(await source.timeline(incident_id), specs)
    mode = "read_write" if live_llm else "replay_only"
    gateway = ModelGateway(config.gateway.model_copy(update={"cache": mode}), recorder=source)
    async with gateway, Store.temporary() as scratch:
        await scratch.create_incident(IncidentIn.model_validate(row.payload_json), incident_id=incident_id)
        await Orchestrator(scratch, gateway, tools, config).run(incident_id)
        copy = await scratch.get_incident(incident_id)
        assert copy is not None  # noqa: S101
        # The original may have been approved or closed since, so compare what the worker produced.
        before = _essence(Context.model_validate(row.checkpoint_json or {}))
        after = _essence(Context.model_validate(copy.checkpoint_json or {}))
        return ReplayReport(same=before == after, original=before, replayed=after)
