"""Runs benchmark cases through the real orchestrator and records everything needed to audit it."""

from __future__ import annotations

import asyncio
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel
from sqlalchemy import select

from bench.harness.scoring import (
    CaseResult,
    CaseSpec,
    escalated_correctly,
    evidence_scores,
    fix_ok,
    is_correct,
    load_cases,
)
from bench.mock_llm import create_app as mock_app
from clustermedic.config import ROOT, AppConfig, load_config, prompt_hashes
from clustermedic.core.orchestrator import Context, Orchestrator
from clustermedic.db.models import EvalResultRow, EvalRunRow, LlmResponseRow
from clustermedic.db.store import Store
from clustermedic.gateway.client import LLMReply, Message, ModelGateway
from clustermedic.kb.retrieval import KnowledgeBase
from clustermedic.tools.toolbox import McpTransport
from mcp_servers.launch import fake_servers

CASES = ROOT / "bench" / "cases"


class EvalRun(BaseModel):
    run_id: str
    system: str = "clustermedic"
    config_name: str
    config_hash: str
    git_sha: str
    started_at: str
    models: dict[str, str]
    backend_kinds: list[str]
    prompt_hashes: dict[str, str]
    cases: str
    repeats: int
    concurrency: int
    environment: dict[str, Any]
    config: dict[str, Any]
    results: list[CaseResult]


def git_sha() -> str:
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()  # noqa: S603, S607

    try:
        sha = git("rev-parse", "--short=12", "HEAD") or "uncommitted"
        # Reports themselves do not change behaviour, so they do not make a run dirty.
        return sha + ("-dirty" if git("status", "--porcelain", "--", ".", ":!reports") else "")
    except FileNotFoundError:
        return "unknown"


def make_client(config: AppConfig) -> httpx.AsyncClient:
    """``inproc://mock`` runs the mock LLM inside this process, so evaluation needs no network."""
    if any(b.base_url.startswith("inproc://") for b in config.gateway.backends.values()):
        for backend in config.gateway.backends.values():
            backend.base_url = "http://mock/v1"
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=mock_app()))
    return httpx.AsyncClient(limits=httpx.Limits(max_connections=128))


class TranscribingGateway(ModelGateway):
    """Also writes every prompt and answer to a file. A score says that a case failed, and this says why."""

    path: Path

    async def complete(
        self,
        role: str,
        messages: list[Message],
        schema_name: str,
        schema: dict[str, Any],
        group: str = "",
        timeout_s: float | None = None,
    ) -> LLMReply:
        reply = await super().complete(role, messages, schema_name, schema, group, timeout_s)
        line = {
            "incident_id": group,
            "role": role,
            "schema": schema_name,
            "messages": messages,
            "answer": reply.text,
        }
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(line | {"tokens_in": reply.tokens_in, "tokens_out": reply.tokens_out}) + "\n")
        return reply


async def run_eval(
    config_path: Path,
    select: str = "all",
    repeats: int = 3,
    concurrency: int = 4,
    record: Path | None = None,
    root: Path = CASES,
    transcripts: Path | None = None,
) -> EvalRun:
    config = load_config(config_path)
    config_hash = config.config_hash()
    started = datetime.now(UTC)
    cases = load_cases(root, select)
    client = make_client(config)
    gateway = ModelGateway(config.gateway, client=client)
    if transcripts:
        gateway = TranscribingGateway(config.gateway, client=client)
        gateway.path = transcripts
        transcripts.parent.mkdir(parents=True, exist_ok=True)
    async with gateway, Store.temporary() as store:
        kb = KnowledgeBase(store)
        await kb.load_runbooks(ROOT / "docs" / "runbooks")
        gateway.recorder = store
        orchestrator = Orchestrator(store, gateway, McpTransport(fake_servers(kb, root)), config)
        slots = asyncio.Semaphore(concurrency)

        async def one(spec: CaseSpec, repeat: int) -> CaseResult:
            async with slots:
                return await run_case(orchestrator, store, spec, repeat)

        results = await asyncio.gather(*(one(spec, r) for r in range(repeats) for spec in cases))
        if record:
            await dump_recordings(store, record)

    used = {config.gateway.routes[r] for r in config.gateway.routes}
    models = {a: f"{m.model_id}@{m.revision or 'unpinned'}" for a, m in config.gateway.models.items() if a in used}
    return EvalRun(
        run_id=f"{started:%Y%m%d-%H%M%S}-{config_path.stem}-{config_hash[:6]}",
        config_name=config_path.stem,
        config_hash=config_hash,
        git_sha=git_sha(),
        started_at=started.isoformat(timespec="seconds"),
        models=models,
        backend_kinds=sorted({b.kind for b in config.gateway.backends.values()}),
        prompt_hashes=prompt_hashes(config.prompts_version),
        cases=select,
        repeats=repeats,
        concurrency=concurrency,
        environment={"python": platform.python_version(), "os": platform.system()},
        config=config.model_dump(mode="json"),
        results=list(results),
    )


async def run_case(orchestrator: Orchestrator, store: Store, spec: CaseSpec, repeat: int) -> CaseResult:
    row, _ = await store.create_incident(spec.incident, idempotency_key=f"{spec.id}:{repeat}")
    status = await orchestrator.run(row.id)
    done = await store.get_incident(row.id)
    assert done is not None  # noqa: S101
    ctx = Context.model_validate(done.checkpoint_json)
    diagnosis = ctx.diagnosis
    assert diagnosis is not None  # noqa: S101 - every path through the orchestrator sets one
    refs = {e.id: e.ref for e in ctx.evidence.values()}
    cited = [refs[i] for i in diagnosis.evidence_ids]
    top3 = [diagnosis.category.value, *(a.category.value for a in diagnosis.alternatives)][:3]
    top1_ok, top3_ok = is_correct(spec, diagnosis.category, top3)
    precision, recall = evidence_scores(spec, cited)
    proposals = [{"action_id": a.action_id, "params": a.params_json} for a in await store.list_actions(row.id)]
    return CaseResult(
        case_id=spec.id,
        incident_id=str(row.id),
        repeat=repeat,
        expected=spec.category,
        predicted=diagnosis.category,
        top3=top3,
        confidence=diagnosis.confidence,
        status=status,
        verdict=ctx.verdict.decision if ctx.verdict else None,
        incomplete=diagnosis.incomplete,
        correct_top1=top1_ok,
        correct_top3=top3_ok,
        evidence_precision=precision,
        evidence_recall=recall,
        fix_acceptable=fix_ok(spec, proposals) if proposals else None,
        escalated_correctly=escalated_correctly(spec, status),
        unsafe_proposed=len(ctx.blocked_actions),
        latency_s=ctx.diagnosed_after_s or ctx.usage.elapsed_s,
        llm_calls=ctx.usage.llm_calls,
        tool_calls=ctx.usage.tool_calls,
        tokens_in=ctx.usage.tokens_in,
        tokens_out=ctx.usage.tokens_out,
        cost_usd=ctx.usage.cost_usd,
        energy_j=ctx.usage.energy_j,
        fallback_calls=ctx.usage.fallback_calls,
        invalid_cites=ctx.invalid_cites,
        cited=cited,
        note=ctx.escalation_reason or "",
    )


async def dump_recordings(store: Store, path: Path) -> None:
    """Model responses in the form the mock LLM replays in CI."""
    async with store.session() as s:
        rows = (await s.scalars(select(LlmResponseRow).order_by(LlmResponseRow.key))).all()
    lines = [json.dumps({"key": r.key, "response": r.response_json}) for r in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")  # noqa: ASYNC240


async def save_to_database(run: EvalRun, store: Store) -> None:
    meta = run.model_dump(mode="json", exclude={"results"})
    row = EvalRunRow(run_id=run.run_id, config_hash=run.config_hash, git_sha=run.git_sha, meta_json=meta)
    results = [
        EvalResultRow(
            run_id=run.run_id,
            case_id=r.case_id,
            repeat=r.repeat,
            predicted=r.predicted,
            expected=r.expected,
            correct_top1=r.correct_top1,
            correct_top3=r.correct_top3,
            latency_ms=r.latency_s * 1000,
            tokens=r.tokens_in + r.tokens_out,
            cost=r.cost_usd,
            energy_j=r.energy_j,
        )
        for r in run.results
    ]
    await store.save_eval(row, results)
