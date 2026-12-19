"""System of record. Postgres in production; SQLite for unit tests and offline evaluation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

EMBEDDING_DIM = 384
Json = JSON().with_variant(JSONB(), "postgresql")
Embedding = Vector(EMBEDDING_DIM).with_variant(JSON(), "sqlite")


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map = {  # noqa: RUF012
        datetime: DateTime(timezone=True),
        dict[str, Any]: Json,
        list[Any]: Json,
    }


class IncidentRow(Base):
    __tablename__ = "incidents"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    idempotency_key: Mapped[str] = mapped_column(String(600), unique=True)
    source: Mapped[str] = mapped_column(String(20))
    external_ref: Mapped[str] = mapped_column(String(200))
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(30), index=True)
    severity: Mapped[str] = mapped_column(String(20))
    payload_json: Mapped[dict[str, Any]]
    checkpoint_json: Mapped[dict[str, Any] | None]
    version: Mapped[int] = mapped_column(Integer, default=0)
    traceparent: Mapped[str | None] = mapped_column(String(60))
    run_config_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(default=now)
    updated_at: Mapped[datetime] = mapped_column(default=now, index=True)
    closed_at: Mapped[datetime | None]


class StepRow(Base):
    __tablename__ = "steps"
    id: Mapped[UUID] = mapped_column(primary_key=True)  # deterministic: uuid5(incident, state, round, agent)
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    agent: Mapped[str] = mapped_column(String(30))
    state: Mapped[str] = mapped_column(String(30))
    round: Mapped[int] = mapped_column(Integer, default=0)
    input_json: Mapped[dict[str, Any]]
    output_json: Mapped[dict[str, Any] | None]
    started_at: Mapped[datetime] = mapped_column(default=now)
    ended_at: Mapped[datetime | None]
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float | None] = mapped_column(Float)
    energy_j: Mapped[float | None] = mapped_column(Float)
    error: Mapped[str | None] = mapped_column(Text)


class ToolCallRow(Base):
    __tablename__ = "tool_calls"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    step_id: Mapped[UUID] = mapped_column(ForeignKey("steps.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    server: Mapped[str] = mapped_column(String(30))
    tool: Mapped[str] = mapped_column(String(60))
    args_json: Mapped[dict[str, Any]]
    result_ref: Mapped[str | None] = mapped_column(Text)
    result_json: Mapped[dict[str, Any]]  # already redacted; this is what makes replay possible
    latency_ms: Mapped[float] = mapped_column(Float)
    ok: Mapped[bool]


class EvidenceRow(Base):
    __tablename__ = "evidence"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    alias: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(10))
    source_ref: Mapped[str] = mapped_column(Text)
    excerpt: Mapped[str] = mapped_column(Text)
    hash: Mapped[str] = mapped_column(String(64))


class DiagnosisRow(Base):
    __tablename__ = "diagnoses"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    round: Mapped[int] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(String(40))
    summary: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    verdict: Mapped[str | None] = mapped_column(String(20))
    incomplete: Mapped[bool] = mapped_column(default=False)
    diagnosis_json: Mapped[dict[str, Any]]
    alternatives_json: Mapped[list[Any]]


class ActionRow(Base):
    __tablename__ = "actions"
    id: Mapped[UUID] = mapped_column(primary_key=True)
    incident_id: Mapped[UUID] = mapped_column(ForeignKey("incidents.id"), index=True)
    action_id: Mapped[str] = mapped_column(String(40))
    params_json: Mapped[dict[str, Any]]
    risk: Mapped[str] = mapped_column(String(10))
    reversible: Mapped[bool]
    dry_run: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str] = mapped_column(Text)
    # proposed | approved | rejected | executing | executed | failed | rolled_back
    status: Mapped[str] = mapped_column(String(20), index=True)
    approvals_needed: Mapped[int] = mapped_column(Integer, default=1)
    approver: Mapped[str | None] = mapped_column(String(200))
    decided_at: Mapped[datetime | None]
    result_json: Mapped[dict[str, Any] | None]
    updated_at: Mapped[datetime] = mapped_column(default=now)


class ApprovalRow(Base):
    """Who approved what, when, and with which parameter changes."""

    __tablename__ = "approvals"
    __table_args__ = (UniqueConstraint("action_row_id", "approver"),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    action_row_id: Mapped[UUID] = mapped_column(ForeignKey("actions.id"), index=True)
    approver: Mapped[str] = mapped_column(String(200))
    params_diff: Mapped[dict[str, Any]]
    at: Mapped[datetime] = mapped_column(default=now)


class AuditRow(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(60))
    target: Mapped[str] = mapped_column(String(200), index=True)
    payload_hash: Mapped[str] = mapped_column(String(64))
    detail_json: Mapped[dict[str, Any]]
    at: Mapped[datetime] = mapped_column(default=now)


class LlmResponseRow(Base):
    """Recorded model responses, keyed by (model, prompt hash, params). Source for replay."""

    __tablename__ = "llm_responses"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    model: Mapped[str] = mapped_column(String(200))
    response_json: Mapped[dict[str, Any]]
    created_at: Mapped[datetime] = mapped_column(default=now)


class KbDocumentRow(Base):
    __tablename__ = "kb_documents"
    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))  # runbook | incident
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[Any] = mapped_column(Embedding)
    metadata_json: Mapped[dict[str, Any]]


class EvalRunRow(Base):
    __tablename__ = "eval_runs"
    run_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    config_hash: Mapped[str] = mapped_column(String(64))
    git_sha: Mapped[str] = mapped_column(String(60))
    meta_json: Mapped[dict[str, Any]]
    created_at: Mapped[datetime] = mapped_column(default=now)


class EvalResultRow(Base):
    __tablename__ = "eval_results"
    __table_args__ = (Index("ix_eval_results_run_case", "run_id", "case_id"),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    run_id: Mapped[str] = mapped_column(ForeignKey("eval_runs.run_id"))
    case_id: Mapped[str] = mapped_column(String(40))
    repeat: Mapped[int] = mapped_column(Integer)
    predicted: Mapped[str] = mapped_column(String(40))
    expected: Mapped[str] = mapped_column(String(40))
    correct_top1: Mapped[bool]
    correct_top3: Mapped[bool]
    latency_ms: Mapped[float] = mapped_column(Float)
    tokens: Mapped[int] = mapped_column(Integer)
    cost: Mapped[float | None] = mapped_column(Float)
    energy_j: Mapped[float | None] = mapped_column(Float)
