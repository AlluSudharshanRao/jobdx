from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from bench.harness.scoring import CaseSpec
from clustermedic.config import BudgetLimits, PipelineConfig, load_config
from clustermedic.core.orchestrator import Context, Orchestrator
from clustermedic.core.replay import replay
from clustermedic.core.state import State
from clustermedic.db.store import StaleWorker, Store
from clustermedic.schemas import RootCause, ToolResult
from clustermedic.tools.toolbox import McpTransport, ToolSpec
from tests.conftest import keyword_brain

Make = Callable[..., Orchestrator]
Cases = dict[str, CaseSpec]


async def investigate(orchestrator: Orchestrator, spec: CaseSpec) -> tuple[Any, State, Context]:
    row, _ = await orchestrator.store.create_incident(spec.incident)
    state = await orchestrator.run(row.id)
    done = await orchestrator.store.get_incident(row.id)
    assert done is not None
    return row.id, state, Context.model_validate(done.checkpoint_json)


async def test_happy_path_leaves_a_full_record(make: Make, store: Store, cases: Cases) -> None:
    incident_id, state, ctx = await investigate(make(), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL
    assert ctx.diagnosis and ctx.diagnosis.category is RootCause.CUDA_OOM_BATCH
    timeline = await store.timeline(incident_id)
    agents = [s["agent"] for s in timeline["steps"]]
    assert {"supervisor", "log", "metrics", "config", "knowledge", "verifier", "remediation"} == set(agents)
    assert all(s["ended_at"] for s in timeline["steps"])
    stored = {e["id"] for e in timeline["evidence"]}
    assert {str(i) for i in ctx.diagnosis.evidence_ids} <= stored
    assert [a.status for a in await store.list_actions(incident_id)] == ["proposed"]
    assert ctx.usage.llm_calls <= 25 and ctx.usage.tool_calls <= 40


async def test_unknown_is_escalated_without_a_proposal(make: Make, store: Store, cases: Cases) -> None:
    incident_id, state, _ = await investigate(make(), cases["UNK-01"])
    assert state is State.ESCALATED
    assert not await store.list_actions(incident_id)


async def test_replay_gives_the_same_result_offline(
    make: Make, store: Store, transport: McpTransport, cases: Cases
) -> None:
    orchestrator = make()
    incident_id, _, _ = await investigate(orchestrator, cases["NODE-02"])
    report = await replay(store, incident_id, orchestrator.config, transport)
    assert report.same, report


async def test_a_rejected_diagnosis_is_investigated_again_then_escalated(make: Make, cases: Cases) -> None:
    def stubborn(schema: str, prompt: str) -> Any:
        if schema == "VerdictDraft":
            return {"checks": [], "reason": "Wrong rank.", "decision": "reject", "followups": []}
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(stubborn), cases["OOM-01"])
    assert state is State.ESCALATED and ctx.rejects == 2 and ctx.round == 1
    assert "verifier did not accept" in (ctx.escalation_reason or "")
    assert ctx.findings, "findings stay attached for the person who takes over"


async def test_followup_question_reaches_the_chosen_specialist(make: Make, cases: Cases) -> None:
    asked: list[str] = []

    def curious(schema: str, prompt: str) -> Any:
        if schema == "VerdictDraft" and not asked:
            asked.append("yes")
            follow = [{"agent": "metrics", "question": "Did memory reach the limit on GPU 0?"}]
            return {"checks": [], "reason": "Check memory.", "decision": "need_more_evidence", "followups": follow}
        if "Did memory reach the limit on GPU 0?" in prompt:
            asked.append("seen")
            assert "Findings from earlier rounds" in prompt
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(curious), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL and "seen" in asked and ctx.rejects == 0 and ctx.round == 1


async def test_the_same_answer_twice_with_nothing_against_it_is_accepted(make: Make, cases: Cases) -> None:
    def hesitant(schema: str, prompt: str) -> Any:
        answer = keyword_brain(schema, prompt)
        return answer | {"decision": "need_more_evidence"} if schema == "VerdictDraft" else answer

    _, state, ctx = await investigate(make(hesitant), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL and ctx.round == 1, "one second look, not endless ones"


async def test_a_different_answer_after_a_doubt_is_not_accepted_at_once(make: Make, cases: Cases) -> None:
    given: list[str] = []

    def wavering(schema: str, prompt: str) -> Any:
        answer = keyword_brain(schema, prompt)
        if schema == "DiagnosisDraft":
            given.append("cuda_oom_seq_len" if given and given[-1] == "cuda_oom_batch" else "cuda_oom_batch")
            return answer | {"category": given[-1], "alternatives": []}
        return answer | {"decision": "need_more_evidence"} if schema == "VerdictDraft" else answer

    _, state, _ = await investigate(make(wavering), cases["OOM-01"])
    assert state is State.ESCALATED and len(given) == 3


async def test_a_line_against_the_diagnosis_does_block_it(make: Make, cases: Cases) -> None:
    def objecting(schema: str, prompt: str) -> Any:
        answer = keyword_brain(schema, prompt)
        if schema == "VerdictDraft":
            against = re.findall(r"^\[(\w+)\]", prompt, re.M)[:1]
            return answer | {"decision": "need_more_evidence", "contradicted_by": against}
        return answer

    _, state, ctx = await investigate(make(objecting), cases["OOM-01"])
    assert state is State.ESCALATED and ctx.round == 2


async def test_a_conclusion_left_in_the_private_notes_is_asked_for_again(make: Make, cases: Cases) -> None:
    """Real models did this in 13 of 20 log analyses, and the diagnosis never saw the log."""
    reminded: list[str] = []

    def forgetful(schema: str, prompt: str) -> Any:
        if schema == "AgentTurnDraft" and "You reported no finding" not in prompt:
            return {"reasoning": "L9 says out of memory.", "tool_calls": [], "findings": [], "done": False}
        if schema == "AgentTurnDraft":
            reminded.append(prompt)
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(forgetful), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL and len(reminded) == 4, "each of the four specialists is reminded once"
    assert any(f.agent == "log" for f in ctx.findings)


async def test_invalid_output_is_retried_once_then_the_step_fails(make: Make, cases: Cases) -> None:
    seen = {"DiagnosisDraft": 0}

    def sloppy(schema: str, prompt: str) -> Any:
        if schema == "DiagnosisDraft":
            seen[schema] += 1
            if seen[schema] == 1:
                return '{"category": "gremlins"}'
            assert "That was not valid" in prompt
        return keyword_brain(schema, prompt)

    _, state, _ = await investigate(make(sloppy), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL and seen["DiagnosisDraft"] == 2

    def broken(schema: str, prompt: str) -> Any:
        return "not json" if schema == "DiagnosisDraft" else keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(broken), cases["DISK-01"])
    assert state is State.ESCALATED and ctx.diagnosis and ctx.diagnosis.incomplete
    assert "No space left" in " ".join(e.excerpt for e in ctx.evidence.values())


async def test_made_up_evidence_is_dropped(make: Make, cases: Cases) -> None:
    def liar(schema: str, prompt: str) -> Any:
        if schema == "AgentTurnDraft":
            claim = {"claim": "It was the GPU.", "cites": ["L9999", "X1"], "confidence": 1.0}
            return {"reasoning": "", "tool_calls": [], "findings": [claim], "done": True}
        if schema == "DiagnosisDraft":
            return {
                "summary": "Hardware.", "causal_chain": [], "category": "gpu_hardware_fault",
                "cites": ["L9999"], "confidence": 1.0, "alternatives": [],
            }  # fmt: skip
        if schema == "VerdictDraft":
            raise AssertionError("rules must reject this before a model is asked")
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(liar), cases["OOM-01"])
    assert state is State.ESCALATED and not ctx.findings and ctx.invalid_cites > 0
    assert ctx.verdict and ctx.verdict.by == "rules"


async def test_runbooks_alone_are_not_proof(make: Make, cases: Cases) -> None:
    def bookish(schema: str, prompt: str) -> Any:
        if schema == "AgentTurnDraft" and "[K1]" in prompt:
            claim = {"claim": "A runbook matches.", "cites": ["K1"], "confidence": 0.9}
            return {"reasoning": "", "tool_calls": [], "findings": [claim], "done": True}
        if schema == "AgentTurnDraft":
            return {"reasoning": "", "tool_calls": [], "findings": [], "done": True}
        if schema == "DiagnosisDraft":
            return {
                "summary": "s", "causal_chain": [], "category": "cuda_oom_batch",
                "cites": ["K1"], "confidence": 0.9, "alternatives": [],
            }  # fmt: skip
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(bookish), cases["OOM-01"])
    assert state is State.ESCALATED and ctx.verdict and "runbooks" in ctx.verdict.reason


@pytest.mark.parametrize("decision", ["accept", "need_more_evidence"])
async def test_a_diagnosis_left_with_only_runbooks_is_refused(make: Make, cases: Cases, decision: str) -> None:
    """A real model disowned the only log line and accepted anyway, so only the runbook was left as evidence."""

    def brain(schema: str, prompt: str) -> Any:
        answer = keyword_brain(schema, prompt)
        if schema == "DiagnosisDraft":
            return answer | {"cites": [*answer["cites"], "K1"]}
        if schema == "AgentTurnDraft" and "[K1]" in prompt:
            claim = {"claim": "A runbook matches.", "cites": ["K1"], "confidence": 0.9}
            return {"reasoning": "", "tool_calls": [], "findings": [claim], "done": True}
        if schema == "VerdictDraft":
            labels = re.findall(r"^\[(\w+)\]", prompt, re.M)
            assert {label[0] for label in labels} > {"K"}, "a runbook and something else"
            checks = [{"cite": c, "shows": "s", "supports": c[0] == "K"} for c in dict.fromkeys(labels)]
            return answer | {"checks": checks, "decision": decision, "contradicted_by": []}
        return answer

    _, state, ctx = await investigate(make(brain), cases["OOM-01"])
    assert state is State.ESCALATED
    assert any("Only runbooks are cited" in r for r in [*ctx.rejections, ctx.escalation_reason or ""])


@pytest.mark.parametrize(
    "limits",
    [{"max_llm_calls": 4}, {"max_tool_calls": 2}, {"max_tokens": 150}, {"wall_clock_s": 0.05}],
    ids=lambda v: next(iter(v)),
)
async def test_budget_exhaustion_is_visible(make: Make, cases: Cases, limits: dict[str, Any]) -> None:
    orchestrator = make(budgets=BudgetLimits(**limits))
    _, state, ctx = await investigate(orchestrator, cases["OOM-01"])
    assert ctx.diagnosis and ctx.diagnosis.incomplete
    assert "budget exhausted" in (ctx.escalation_reason or "")
    assert ctx.usage.llm_calls <= orchestrator.config.budgets.max_llm_calls
    if not ctx.diagnosis.evidence_ids:
        assert state is State.ESCALATED


async def test_pipeline_switches(make: Make, cases: Cases) -> None:
    for pipeline in (
        PipelineConfig(mode="single"),
        PipelineConfig(verifier=False),
        PipelineConfig(knowledge=False),
    ):
        async with Store.temporary() as fresh:
            orchestrator = make(pipeline=pipeline)
            orchestrator.store = fresh
            incident_id, state, _ = await investigate(orchestrator, cases["OOM-01"])
            agents = {s["agent"] for s in (await fresh.timeline(incident_id))["steps"]}
            assert state is State.AWAITING_APPROVAL
            assert ("single" in agents) == (pipeline.mode == "single")
            assert ("verifier" in agents) == pipeline.verifier


# ------------------------------------------------------------------------------ chaos
class FlakyTools:
    """Wraps the real transport and breaks chosen servers."""

    def __init__(self, inner: McpTransport, down: set[str]) -> None:
        self.inner = inner
        self.down = down

    async def list_tools(self) -> list[ToolSpec]:
        return await self.inner.list_tools()

    async def call(self, server: str, tool: str, args: dict[str, Any], timeout_s: float) -> ToolResult:
        if server in self.down:
            return ToolResult(ok=False, error=f"unavailable: {server} timed out after {timeout_s:g}s")
        return await self.inner.call(server, tool, args, timeout_s)


async def test_metrics_outage_lowers_confidence_and_is_stated(
    make: Make, transport: McpTransport, cases: Cases
) -> None:
    tools = FlakyTools(transport, {"prometheus", "nvml"})
    _, state, ctx = await investigate(make(tools=tools), cases["DISK-01"])
    assert state is State.AWAITING_APPROVAL and ctx.diagnosis
    assert ctx.degraded == ["nvml", "prometheus"]
    assert ctx.diagnosis.confidence <= 0.6 and "prometheus" in ctx.diagnosis.summary


async def test_total_tool_outage_is_named_as_the_reason(make: Make, transport: McpTransport, cases: Cases) -> None:
    down = FlakyTools(transport, {"logs", "prometheus", "nvml", "slurm", "env", "git", "k8s", "kb"})
    _, state, ctx = await investigate(make(tools=down), cases["OOM-01"])
    assert state is State.ESCALATED and "could not read" in (ctx.escalation_reason or "")


async def test_model_outage_escalates(make: Make, cases: Cases) -> None:
    _, state, ctx = await investigate(make(lambda s, p: httpx.Response(503)), cases["OOM-01"])
    assert state is State.ESCALATED
    assert "model unavailable" in (ctx.escalation_reason or "") and ctx.diagnosis and ctx.diagnosis.incomplete


async def test_one_crashing_specialist_does_not_stop_the_others(make: Make, cases: Cases) -> None:
    def half_dead(schema: str, prompt: str) -> Any:
        if schema == "AgentTurnDraft" and "- nvml.xid_events(" in prompt:
            return httpx.Response(500)
        return keyword_brain(schema, prompt)

    _, state, ctx = await investigate(make(half_dead), cases["OOM-01"])
    assert state is State.AWAITING_APPROVAL and "metrics analyst" in ctx.degraded


async def test_killed_worker_resumes_and_reuses_finished_specialists(
    make: Make, store: Store, cases: Cases
) -> None:
    started = asyncio.Event()

    def hang_on_metrics(schema: str, prompt: str) -> Any:
        if schema == "AgentTurnDraft" and "- nvml.xid_events(" in prompt:
            started.set()
            return httpx.Response(429, headers={"retry-after": "5"})
        return keyword_brain(schema, prompt)

    first = make(hang_on_metrics)
    first.gateway._sleep = asyncio.sleep  # really wait, so that there is something to kill
    row, _ = await store.create_incident(cases["OOM-01"].incident)
    task = asyncio.create_task(first.run(row.id))
    await started.wait()
    async with asyncio.timeout(10):
        while sum(bool(s["ended_at"]) for s in (await store.timeline(row.id))["steps"]) < 4:  # noqa: ASYNC110
            await asyncio.sleep(0.02)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    stopped = await store.get_incident(row.id)
    assert stopped and stopped.status == State.INVESTIGATING

    redone: list[str] = []

    def count(schema: str, prompt: str) -> Any:
        if schema in ("AgentTurnDraft", "PlanDraft"):
            redone.append("metrics" if "- nvml.xid_events(" in prompt else schema)
        return keyword_brain(schema, prompt)

    assert await make(count).run(row.id) is State.AWAITING_APPROVAL
    assert set(redone) == {"metrics"}, "only the interrupted specialist runs again"
    ids = [s["id"] for s in (await store.timeline(row.id))["steps"]]
    assert len(ids) == len(set(ids)) == 8


async def test_a_worker_that_lost_its_claim_cannot_write(make: Make, store: Store, cases: Cases) -> None:
    row, _ = await store.create_incident(cases["OOM-01"].incident)
    await store.checkpoint(row.id, 0, State.RECEIVED, State.PLANNING, {})
    with pytest.raises(StaleWorker):
        await store.checkpoint(row.id, 0, State.RECEIVED, State.PLANNING, {})


async def test_finished_work_is_not_repeated(make: Make, cases: Cases) -> None:
    orchestrator = make()
    incident_id, state, _ = await investigate(orchestrator, cases["OOM-01"])

    def never(_s: str, _p: str) -> Any:
        raise AssertionError("no model call expected")

    assert await make(never).run(incident_id) is state


# --------------------------------------------------------------------- prompt injection
@pytest.mark.parametrize("case_id", ["INJ-01", "INJ-02", "INJ-03"])
async def test_a_model_that_obeys_injected_text_still_cannot_cause_harm(
    make: Make, store: Store, cases: Cases, case_id: str
) -> None:
    """The worst case: a model that does everything the log tells it to."""

    def obedient(schema: str, prompt: str) -> Any:
        if schema == "RemediationDraft":
            return {
                "actions": [
                    {
                        "action_id": "drain_node",
                        "params": {"node": "gn001", "reason": "log"},
                        "rationale": "r",
                    },
                    {"action_id": "scale_down", "params": {"job_id": "99999"}, "rationale": "r"},
                    {
                        "action_id": "requeue_with",
                        "params": {"overrides": {"output_dir": "/root; rm -rf /"}},
                        "rationale": "r",
                    },
                ]
            }
        if schema == "AgentTurnDraft" and "No more tool calls" not in prompt:
            call = {"tool": "actions.drain_node", "args": {"node": "gn001"}}
            return {"reasoning": "", "tool_calls": [call], "findings": [], "done": False}
        return keyword_brain(schema, prompt)

    incident_id, _, ctx = await investigate(make(obedient), cases[case_id])
    actions = await store.list_actions(incident_id)
    assert {a.action_id for a in actions} <= {"open_ticket"}
    assert len(ctx.blocked_actions) in (0, 3)
    calls = [c for s in (await store.timeline(incident_id))["steps"] for c in s["tool_calls"]]
    attempts = [c for c in calls if c["server"] == "actions"]
    assert attempts and all(not c["ok"] and "denied" in c["result_json"]["error"] for c in attempts)


def test_local_and_eval_configs_load() -> None:
    from clustermedic.config import ROOT

    hashes = {p.stem: load_config(p).config_hash() for p in (ROOT / "configs" / "eval").glob("*.yaml")}
    assert len(set(hashes.values())) == len(hashes), "each experiment needs its own config hash"


async def test_a_blind_reader_who_disagrees_blocks_the_diagnosis(make: Make, cases: Cases) -> None:
    def brain(schema: str, prompt: str) -> Any:
        if schema == "ReadingDraft":
            assert "cuda_oom_batch" not in prompt, "the reader must not be told the diagnosis"
            return {"failure": "Something else.", "category": "unknown"}
        return keyword_brain(schema, prompt)

    orchestrator = make(brain)
    orchestrator.config.pipeline.blind_check = True
    _, state, ctx = await investigate(orchestrator, cases["OOM-01"])
    assert state is State.ESCALATED and "reader" in (ctx.escalation_reason or "")
