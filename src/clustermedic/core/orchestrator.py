"""Drives one incident through the state machine, with a checkpoint after every transition.

A worker that dies loses at most the step it was running. The next worker loads the checkpoint,
reuses specialist steps that already finished, and carries on.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID, uuid5

import structlog
from pydantic import BaseModel, Field

from clustermedic.actions.catalog import approvals_needed, ticket
from clustermedic.agents.remediation import plan_remediation
from clustermedic.agents.runtime import Deps, StepFailed, StepUsage
from clustermedic.agents.specialists import SpecialistRun
from clustermedic.agents.supervisor import default_plan, make_plan, partial_diagnosis, synthesize
from clustermedic.agents.verifier import check_rules, read_blind, verify
from clustermedic.config import AppConfig
from clustermedic.core.budget import Budget, BudgetExceeded, Usage
from clustermedic.core.state import WORKER_STATES, State
from clustermedic.db.models import DiagnosisRow, StepRow, ToolCallRow, now
from clustermedic.db.store import Store
from clustermedic.gateway.client import GatewayError, ModelGateway
from clustermedic.observability import metrics
from clustermedic.observability.logging import log
from clustermedic.observability.tracing import span
from clustermedic.schemas import (
    ActionProposal,
    AgentName,
    Assignment,
    Diagnosis,
    Evidence,
    Finding,
    IncidentIn,
    Plan,
    RootCause,
    Verdict,
)
from clustermedic.tools.toolbox import CallRecord, ToolTransport, degraded_servers


class Context(BaseModel):
    """The checkpoint: everything needed to continue an incident on another machine."""

    plan: Plan | None = None
    round: int = 0
    rejects: int = 0
    rejections: list[str] = Field(default_factory=list)
    followups: list[Assignment] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    evidence: dict[str, Evidence] = Field(default_factory=dict)
    degraded: list[str] = Field(default_factory=list)
    diagnosis: Diagnosis | None = None
    verdict: Verdict | None = None
    doubted: RootCause | None = None  # the last diagnosis for which the verifier only wanted more evidence
    blocked_actions: list[str] = Field(default_factory=list)
    invalid_cites: int = 0
    diagnosed_after_s: float | None = None
    escalation_reason: str | None = None
    usage: Usage = Field(default_factory=Usage)


class _Step:
    """Mutable view of the step in progress; the recorder writes it out."""

    def __init__(self) -> None:
        self.usage = StepUsage()
        self.output: dict[str, Any] = {}
        self.records: Sequence[CallRecord] = ()
        self.evidence: Sequence[Evidence] = ()
        self.error: str | None = None


class Orchestrator:
    def __init__(self, store: Store, gateway: ModelGateway, transport: ToolTransport, config: AppConfig) -> None:
        self.store = store
        self.gateway = gateway
        self.transport = transport
        self.config = config
        self.config_hash = config.config_hash()

    async def run(self, incident_id: UUID) -> State:
        row = await self.store.get_incident(incident_id)
        if row is None:
            raise LookupError(f"no incident {incident_id}")
        state = State(row.status)
        if state not in WORKER_STATES:
            return state  # a duplicate delivery of finished work

        ctx = Context.model_validate(row.checkpoint_json or {})
        budget = Budget(self.config.budgets, ctx.usage)
        incident = IncidentIn.model_validate(row.payload_json)
        deps = Deps(incident_id, incident, self.config, self.gateway, self.transport, budget)
        version = row.version
        structlog.contextvars.bind_contextvars(incident_id=str(incident_id))
        attributes = {
            "clustermedic.incident_id": str(incident_id),
            "clustermedic.config_hash": self.config_hash,
        }
        try:
            with span("incident.investigate", attributes, parent=row.traceparent) as current:
                while state in WORKER_STATES:
                    target = await self._advance(state, deps, ctx)
                    budget.sync_clock()
                    if state is State.VERIFYING and target is not State.INVESTIGATING:
                        ctx.diagnosed_after_s = budget.elapsed()
                    if target not in WORKER_STATES:
                        await self._finish(deps, ctx, target)
                    version = await self.store.checkpoint(
                        incident_id, version, state, target, ctx.model_dump(mode="json"), self.config_hash
                    )
                    log.info("transition", source=state, target=target, round=ctx.round)
                    state = target
                current.set_attribute("clustermedic.status", state)
        finally:
            structlog.contextvars.unbind_contextvars("incident_id")
        metrics.INCIDENTS.labels(state).inc()
        return state

    async def _advance(self, state: State, deps: Deps, ctx: Context) -> State:
        handlers = {
            State.RECEIVED: self._received,
            State.PLANNING: self._plan,
            State.INVESTIGATING: self._investigate,
            State.SYNTHESIZING: self._synthesize,
            State.VERIFYING: self._verify,
            State.PROPOSING: self._propose,
        }
        try:
            async with asyncio.timeout(max(deps.budget.remaining_s(), 0.001)):
                return await handlers[state](deps, ctx)
        except BudgetExceeded as exc:
            reason, resource = str(exc), exc.resource
        except TimeoutError:
            reason, resource = "budget exhausted: wall_clock", "wall_clock"
        except (GatewayError, StepFailed) as exc:
            reason, resource = f"model unavailable or unusable: {exc}", None
        if resource:
            metrics.BUDGET_EXHAUSTED.labels(resource).inc()
        log.warning("investigation_cut_short", state=state, reason=reason)
        ctx.escalation_reason = reason
        # Keep a diagnosis we already have, but say clearly that nobody finished checking it.
        if ctx.diagnosis and state in (State.VERIFYING, State.PROPOSING):
            ctx.diagnosis.incomplete = True
        else:
            ctx.diagnosis = partial_diagnosis(ctx.findings, ctx.evidence, reason)
        await self._save_diagnosis(deps, ctx, "incomplete")
        return State.ESCALATED

    # ------------------------------------------------------------------ state handlers
    async def _received(self, _deps: Deps, _ctx: Context) -> State:
        return State.PLANNING

    async def _plan(self, deps: Deps, ctx: Context) -> State:
        if self.config.pipeline.mode == "single":
            ctx.plan = Plan(hypotheses=[], assignments=[])
            return State.INVESTIGATING
        async with self._step(deps, AgentName.SUPERVISOR, State.PLANNING, ctx.round, {}) as step:
            try:
                ctx.plan = await make_plan(deps, step.usage)
            except StepFailed as exc:
                step.error = str(exc)
                ctx.plan = default_plan(self.config.pipeline.knowledge)
            step.output = ctx.plan.model_dump(mode="json")
        return State.INVESTIGATING

    async def _investigate(self, deps: Deps, ctx: Context) -> State:
        plan = ctx.plan or default_plan(self.config.pipeline.knowledge)
        work: list[tuple[AgentName, str]]
        if self.config.pipeline.mode == "single":
            question = "Find the root cause." if not ctx.rejections else ctx.rejections[-1]
            work = [(AgentName.SINGLE, question)]
        elif ctx.round == 0:
            work = [(AgentName(a.agent), a.question) for a in plan.assignments]
        else:
            chosen = {a.agent: a.question for a in ctx.followups}
            if not self.config.pipeline.knowledge:
                chosen.pop("knowledge", None)
            if not chosen:
                reason = ctx.rejections[-1] if ctx.rejections else "Look for missing evidence."
                chosen = {"log": reason, "config": reason}
            work = [(AgentName(agent), question) for agent, question in chosen.items()]

        runs = [
            SpecialistRun(deps, agent, question, plan.hypotheses, ctx.round, ctx.findings, ctx.evidence)
            for agent, question in work
        ]
        steps: dict[AgentName, _Step] = {}
        async with asyncio.TaskGroup() as group:
            for run in runs:
                group.create_task(self._run_specialist(deps, run, steps))

        # Merge in assignment order, not completion order, so that later prompts are reproducible.
        degraded = set(ctx.degraded)
        exhausted = None
        for run in runs:
            step = steps[run.agent]
            ctx.findings = [*ctx.findings, *(Finding.model_validate(f) for f in step.output["findings"])]
            ctx.evidence = ctx.evidence | {e.alias: e for e in step.evidence}
            ctx.invalid_cites += int(step.output["invalid_cites"])
            degraded |= set(step.output["degraded"])
            if step.error and step.error.startswith("budget"):
                exhausted = step.error
        ctx.degraded = sorted(degraded)
        if exhausted and not ctx.findings:
            raise BudgetExceeded(exhausted.rsplit(": ", 1)[-1])
        ctx.escalation_reason = exhausted
        return State.SYNTHESIZING

    async def _run_specialist(self, deps: Deps, run: SpecialistRun, steps: dict[AgentName, _Step]) -> None:
        """Never raises for an agent's own failure: one broken specialist must not cancel the others."""
        step_id = self._step_id(deps, State.INVESTIGATING, run.round, run.agent)
        done = await self.store.get_step(step_id)
        if done and done.ended_at and not done.error and done.output_json:
            step = _Step()
            step.output = done.output_json
            step.evidence = [Evidence.model_validate(e) for e in done.output_json["evidence"]]
            steps[run.agent] = step
            log.info("step_reused", agent=run.agent)
            return
        request = {"question": run.question, "hypotheses": run.hypotheses}
        async with self._step(deps, run.agent, State.INVESTIGATING, run.round, request) as step:
            steps[run.agent] = step
            limit = self.config.budgets.agent_timeout_s
            if run.agent is AgentName.SINGLE:
                limit *= 3  # it does the work of the parallel specialists one after another
            # Stop early enough that what was found can still be synthesised and verified.
            wall = self.config.budgets.wall_clock_s
            limit = max(min(limit, deps.budget.remaining_s() - 0.15 * wall), 0.001)
            try:
                async with asyncio.timeout(limit):
                    await run.run()
            except TimeoutError:
                step.error = f"timed out after {limit:g}s"
            except (BudgetExceeded, GatewayError, StepFailed) as exc:
                step.error = str(exc)
            degraded = degraded_servers(run.records)
            if step.error and not run.findings:
                degraded.add(f"{run.agent} analyst")
            step.usage = run.usage
            step.records = run.records
            step.evidence = run.cited()
            step.output = {
                "findings": [f.model_dump(mode="json") for f in run.findings],
                "evidence": [e.model_dump(mode="json") for e in step.evidence],
                "invalid_cites": run.book.invalid_cites,
                "degraded": sorted(degraded),
            }

    async def _synthesize(self, deps: Deps, ctx: Context) -> State:
        async with self._step(deps, AgentName.SUPERVISOR, State.SYNTHESIZING, ctx.round, {}) as step:
            ctx.diagnosis = await synthesize(
                deps, ctx.findings, ctx.evidence, ctx.degraded, ctx.rejections, step.usage
            )
            if ctx.escalation_reason:  # a budget ran out while investigating
                ctx.diagnosis.incomplete = True
            step.output = ctx.diagnosis.model_dump(mode="json")
        await self._save_diagnosis(deps, ctx, None)
        return State.VERIFYING

    async def _verify(self, deps: Deps, ctx: Context) -> State:
        assert ctx.diagnosis is not None  # noqa: S101 - set by the previous state
        if ctx.diagnosis.category is RootCause.UNKNOWN:
            reason = "the evidence does not identify one cause"
            if ctx.degraded:  # an outage is a different problem for the person on call than a puzzle
                reason = f"could not read {', '.join(ctx.degraded)}, and the rest does not identify one cause"
            ctx.escalation_reason = ctx.escalation_reason or reason
            await self._save_diagnosis(deps, ctx, "unknown")
            return State.ESCALATED
        if not self.config.pipeline.verifier:
            return State.PROPOSING

        request = {"category": ctx.diagnosis.category, "evidence_ids": ctx.diagnosis.evidence_ids}
        async with self._step(deps, AgentName.VERIFIER, State.VERIFYING, ctx.round, request) as step:
            ctx.verdict, step.records = await verify(deps, ctx.diagnosis, ctx.findings, ctx.evidence, step.usage)
            step.output = ctx.verdict.model_dump(mode="json")
        if (
            self.config.pipeline.second_look
            and ctx.verdict.decision == "need_more_evidence"
            and ctx.verdict.nothing_against
            and ctx.doubted == ctx.diagnosis.category
        ):
            # A second investigation came to the same answer, and still no line speaks against it. Wanting more
            # detail is then no reason to hold it back: a person decides about the fix.
            ctx.verdict.decision = "accept"
        if ctx.verdict.decision == "accept":
            # Keep only evidence the verifier stands behind, and see whether that is still enough.
            kept = [e for e in ctx.evidence.values() if e.id in ctx.diagnosis.evidence_ids]
            kept = [e for e in kept if e.alias not in ctx.verdict.unsupported]
            if ruled := check_rules(kept, []):
                ruled.unsupported = ctx.verdict.unsupported
                ctx.verdict = ruled
            else:
                ids = {e.id for e in kept}
                ctx.diagnosis.evidence_ids = [i for i in ctx.diagnosis.evidence_ids if i in ids]
        if ctx.verdict.decision == "accept" and self.config.pipeline.blind_check:
            async with self._step(deps, AgentName.VERIFIER, State.VERIFYING, 100 + ctx.round, request) as step:
                objection = await read_blind(deps, ctx.diagnosis, ctx.evidence, step.usage)
                step.output = {"objection": objection}
            if objection:
                ctx.verdict = Verdict(decision="reject", reason=objection)
        if ctx.verdict.decision == "accept":
            await self._save_diagnosis(deps, ctx, "accept")
            return State.PROPOSING

        await self._save_diagnosis(deps, ctx, ctx.verdict.decision)
        ctx.rejects += int(ctx.verdict.decision == "reject")
        ctx.doubted = ctx.diagnosis.category if ctx.verdict.decision == "need_more_evidence" else None
        limits = self.config.pipeline
        if ctx.rejects >= limits.max_rejects or ctx.round >= limits.max_investigation_loops:
            ctx.escalation_reason = f"verifier did not accept the diagnosis: {ctx.verdict.reason}"
            return State.ESCALATED
        ctx.rejections.append(f"{ctx.diagnosis.category}: {ctx.verdict.reason}")
        ctx.followups = ctx.verdict.followups
        ctx.round += 1
        return State.INVESTIGATING

    async def _propose(self, deps: Deps, ctx: Context) -> State:
        assert ctx.diagnosis is not None  # noqa: S101 - set two states ago
        proposals: list[ActionProposal] = []
        blocked: list[str] = []
        async with self._step(deps, AgentName.REMEDIATION, State.PROPOSING, ctx.round, {}) as step:
            try:
                proposals, blocked = await plan_remediation(deps, ctx.diagnosis, ctx.evidence, step.usage)
            except (StepFailed, GatewayError, BudgetExceeded) as exc:
                step.error = str(exc)  # the diagnosis stands; a person takes it from here
            if not proposals:
                title = f"{ctx.diagnosis.category}: {deps.incident.title}"
                proposals = [ticket(deps.incident, title, ctx.diagnosis.summary)]
            step.output = {"proposals": [p.model_dump(mode="json") for p in proposals], "blocked": blocked}
        ctx.blocked_actions = blocked
        for reason in blocked:
            metrics.UNSAFE_PROPOSALS.inc()
            await self.store.audit("policy", "action.blocked", str(deps.incident_id), {"reason": reason})
        await self.store.save_proposals(deps.incident_id, proposals, approvals_needed(self.config.actions))
        return State.AWAITING_APPROVAL

    # ------------------------------------------------------------------------ records
    async def _finish(self, deps: Deps, ctx: Context, target: State) -> None:
        group = str(deps.incident_id)
        ctx.usage.energy_j = self.gateway.incident_energy(group)
        self.gateway.forget(group)
        if ctx.diagnosed_after_s is None:
            ctx.diagnosed_after_s = deps.budget.elapsed()
        metrics.INCIDENT_DURATION.observe(ctx.diagnosed_after_s)
        if target is State.ESCALATED:
            detail = {"reason": ctx.escalation_reason or ""}
            await self.store.audit("orchestrator", "incident.escalated", group, detail)

    async def _save_diagnosis(self, deps: Deps, ctx: Context, verdict: str | None) -> None:
        d = ctx.diagnosis
        assert d is not None  # noqa: S101
        await self.store.save_diagnosis(
            DiagnosisRow(
                id=uuid5(deps.incident_id, f"diagnosis:{ctx.round}"),
                incident_id=deps.incident_id,
                round=ctx.round,
                category=d.category,
                summary=d.summary,
                confidence=d.confidence,
                verdict=verdict,
                incomplete=d.incomplete,
                diagnosis_json=d.model_dump(mode="json"),
                alternatives_json=[a.model_dump(mode="json") for a in d.alternatives],
            )
        )

    @staticmethod
    def _step_id(deps: Deps, state: State, round_: int, agent: AgentName) -> UUID:
        return uuid5(deps.incident_id, f"{state}:{round_}:{agent}")

    @asynccontextmanager
    async def _step(
        self, deps: Deps, agent: AgentName, state: State, round_: int, request: dict[str, Any]
    ) -> AsyncIterator[_Step]:
        step = _Step()
        step_id = self._step_id(deps, state, round_, agent)
        request = {k: [str(x) for x in v] if isinstance(v, list) else str(v) for k, v in request.items()}
        row = StepRow(
            id=step_id,
            incident_id=deps.incident_id,
            agent=agent,
            state=state,
            round=round_,
            input_json=request,
            started_at=now(),
        )
        await self.store.save_step(row)
        started = time.perf_counter()
        structlog.contextvars.bind_contextvars(step_id=str(step_id))
        attributes = {
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": str(agent),
            "clustermedic.step_id": str(step_id),
        }
        try:
            with span(f"invoke_agent {agent}", attributes):
                yield step
        except Exception as exc:
            step.error = step.error or str(exc) or type(exc).__name__
            raise
        finally:
            # A cancelled step keeps ended_at empty, which is what makes a resumed worker redo it.
            metrics.STEP_DURATION.labels(agent).observe(time.perf_counter() - started)
            if step.output or step.error:
                await self.store.save_step(
                    StepRow(
                        id=step_id,
                        incident_id=deps.incident_id,
                        agent=agent,
                        state=state,
                        round=round_,
                        input_json=request,
                        output_json=step.output or None,
                        started_at=row.started_at,
                        ended_at=now(),
                        tokens_in=step.usage.tokens_in,
                        tokens_out=step.usage.tokens_out,
                        cost_usd=step.usage.cost_usd,
                        energy_j=step.usage.energy_j,
                        error=step.error,
                    ),
                    [self._tool_row(step_id, i, r) for i, r in enumerate(step.records)],
                    step.evidence,
                )
            structlog.contextvars.unbind_contextvars("step_id")

    @staticmethod
    def _tool_row(step_id: UUID, seq: int, record: CallRecord) -> ToolCallRow:
        return ToolCallRow(
            id=uuid5(step_id, f"tool:{seq}"),
            step_id=step_id,
            seq=seq,
            server=record.server[:30],
            tool=record.tool[:60],
            args_json=record.args,
            result_ref=record.result.source_ref,
            result_json=record.result.model_dump(mode="json"),
            latency_ms=record.latency_ms,
            ok=record.result.ok,
        )
