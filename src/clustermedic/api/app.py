"""REST API, webhooks, live event stream and the server-rendered UI."""

from __future__ import annotations

import asyncio
import json
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.sessions import SessionMiddleware

from clustermedic import __version__
from clustermedic.actions.catalog import CATALOG, validate_params
from clustermedic.config import ROOT, AppConfig
from clustermedic.core.queue import RedisQueue
from clustermedic.core.state import State
from clustermedic.db.models import ActionRow, IncidentRow
from clustermedic.db.store import Conflict, StaleWorker, Store, plain
from clustermedic.kb.retrieval import KnowledgeBase
from clustermedic.observability import metrics
from clustermedic.observability.logging import log
from clustermedic.observability.tracing import span, traceparent
from clustermedic.schemas import IncidentIn, RootCause
from clustermedic.security.authz import KeyRing, Principal, Role, hash_key

MAX_BODY_BYTES = 256 * 1024
TERMINAL = (State.CLOSED, State.ESCALATED)


@dataclass
class Services:
    store: Store
    incidents: RedisQueue
    actions: RedisQueue
    config: AppConfig
    keys: KeyRing
    session_secret: str
    requests_per_minute: int = 120
    secure_cookies: bool = False


class IncidentOut(BaseModel):
    id: UUID
    source: str
    external_ref: str
    title: str
    status: str
    severity: str
    created_at: str
    duplicate: bool = False
    diagnosis: dict[str, Any] | None = None
    usage: dict[str, Any] | None = None
    escalation_reason: str | None = None
    actions: list[dict[str, Any]] = Field(default_factory=list)


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    params: dict[str, Any] | None = Field(default=None, description="Edited parameters, if any")


class Resolution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: RootCause
    fix: str = Field(min_length=3, max_length=2000)


class AlertmanagerAlert(BaseModel):
    status: str
    labels: dict[str, str] = Field(default_factory=dict)
    annotations: dict[str, str] = Field(default_factory=dict)
    starts_at: str | None = Field(default=None, alias="startsAt")
    fingerprint: str | None = None


class AlertmanagerPayload(BaseModel):
    alerts: list[AlertmanagerAlert] = Field(max_length=100)


class SlurmPayload(BaseModel):
    job_id: str = Field(min_length=1, max_length=100)
    state: str = Field(max_length=60)
    exit_code: str = Field(default="", max_length=30)
    node: str | None = Field(default=None, max_length=200)
    job_name: str = Field(default="", max_length=200)
    started_at: datetime | None = None
    ended_at: datetime | None = None


def incident_out(row: IncidentRow, duplicate: bool = False) -> IncidentOut:
    ctx = row.checkpoint_json or {}
    return IncidentOut(
        id=row.id,
        source=row.source,
        external_ref=row.external_ref,
        title=row.title,
        status=row.status,
        severity=row.severity,
        created_at=row.created_at.isoformat(),
        duplicate=duplicate,
        diagnosis=ctx.get("diagnosis"),
        usage=ctx.get("usage"),
        escalation_reason=ctx.get("escalation_reason"),
    )


class RateLimiter:
    """Sliding one-minute window per caller, kept in this process."""

    def __init__(self, per_minute: int) -> None:
        self.per_minute = per_minute
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, caller: str) -> None:
        now = time.monotonic()
        window = self.hits[caller]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= self.per_minute:
            raise HTTPException(429, "rate limit exceeded", headers={"Retry-After": "60"})
        window.append(now)


class SecurityMiddleware:
    """Caps request bodies and adds security headers. Plain ASGI, so event streams are not buffered.

    No CORS headers are ever sent, so pages on other origins cannot read responses.
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        body = b""
        if scope["method"] in ("POST", "PUT", "PATCH"):
            more = True
            while more:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body += message.get("body", b"")
                more = message.get("more_body", False)
                if len(body) > MAX_BODY_BYTES:
                    await Response("request body too large", status_code=413)(scope, receive, send)
                    return
            sent = False

            async def replay() -> Any:
                nonlocal sent
                if sent:
                    return await receive()
                sent = True
                return {"type": "http.request", "body": body, "more_body": False}

            inner = replay
        else:
            inner = receive

        docs = scope["path"].startswith(("/docs", "/redoc"))

        async def send_with_headers(message: Any) -> None:
            if message["type"] == "http.response.start":
                extra = [(b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY")]
                if not docs:  # the generated API docs load their scripts from a CDN
                    extra.append((b"content-security-policy", b"default-src 'self'; frame-ancestors 'none'"))
                message["headers"] = [*message.get("headers", []), *extra]
            await send(message)

        await self.app(scope, inner, send_with_headers)


def create_app(services: Services) -> FastAPI:
    store, config = services.store, services.config
    limiter = RateLimiter(services.requests_per_minute)
    templates = Jinja2Templates(directory=str(ROOT / "ui" / "templates"))

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        await services.incidents.setup()
        await services.actions.setup()
        yield

    app = FastAPI(title="ClusterMedic", version=__version__, lifespan=lifespan)
    app.add_middleware(
        SessionMiddleware,
        secret_key=services.session_secret,
        session_cookie="clustermedic",
        same_site="strict",
        https_only=services.secure_cookies,
        max_age=8 * 3600,
    )
    app.add_middleware(SecurityMiddleware)
    app.mount("/static", StaticFiles(directory=str(ROOT / "ui" / "static")), name="static")

    # ------------------------------------------------------------------------ auth
    def identify(request: Request, x_api_key: Annotated[str | None, Header()] = None) -> Principal:
        digest = hash_key(x_api_key) if x_api_key else None
        if digest is None and "key_digest" in request.session:
            digest = str(request.session["key_digest"])
            # A cookie is sent automatically, so a state change must also come from our own pages.
            origin = request.headers.get("sec-fetch-site", "same-origin")
            if request.method != "GET" and origin != "same-origin":
                raise HTTPException(403, "cross-site request refused")
        principal = services.keys.lookup_digest(digest) if digest else None
        if principal is None:
            raise HTTPException(401, "missing or unknown API key")
        limiter.check(principal.name)
        return principal

    def require(role: Role) -> Callable[..., Principal]:
        def check(principal: Principal = Depends(identify)) -> Principal:
            if principal.role < role:
                raise HTTPException(403, f"needs role {role.name.lower()}")
            return principal

        return check

    ingest = Depends(require(Role.INGEST))
    viewer = Depends(require(Role.VIEWER))
    approver = Depends(require(Role.APPROVER))
    admin = Depends(require(Role.ADMIN))

    # ---------------------------------------------------------------------- ingest
    async def submit(incident: IncidentIn, key: str | None = None) -> IncidentOut:
        depth = await services.incidents.depth()
        metrics.QUEUE_DEPTH.set(depth)
        if depth >= config.queue_high_watermark:
            raise HTTPException(429, "queue is full", headers={"Retry-After": "30"})
        with span("incident.received", {"clustermedic.source": incident.source}):
            parent = traceparent()
            row, created = await store.create_incident(incident, key, parent)
            if created:
                metrics.INCIDENTS.labels(State.RECEIVED).inc()
                headers = {"traceparent": parent} if parent else {}
                await services.incidents.publish({"incident_id": str(row.id)}, headers)
                log.info("incident_received", incident_id=str(row.id), source=incident.source)
        return incident_out(row, duplicate=not created)

    @app.post("/v1/incidents", status_code=202, dependencies=[ingest])
    async def create(
        incident: IncidentIn,
        response: Response,
        idempotency_key: Annotated[str | None, Header(max_length=200)] = None,
    ) -> IncidentOut:
        out = await submit(incident, idempotency_key)
        if out.duplicate:
            response.status_code = 200
        return out

    @app.post("/v1/webhooks/alertmanager", status_code=202, dependencies=[ingest])
    async def alertmanager(payload: AlertmanagerPayload) -> list[IncidentOut]:
        out = []
        for alert in payload.alerts:
            if alert.status != "firing":
                continue
            labels = alert.labels
            name = labels.get("alertname", "alert")
            target = labels.get("job_id") or labels.get("pod") or labels.get("instance") or name
            severities: dict[str, Literal["info", "warning", "critical"]] = {
                "info": "info",
                "critical": "critical",
            }
            incident = IncidentIn(
                source="alertmanager",
                external_ref=target[:200],
                title=(alert.annotations.get("summary") or name)[:500],
                severity=severities.get(labels.get("severity", ""), "warning"),
                node=labels.get("node") or labels.get("Hostname"),
                namespace=labels.get("namespace"),
                pod=labels.get("pod"),
                # A new firing has a new start time, so it is a new incident; repeats are not.
                dedupe_hint=f"{alert.fingerprint or name}:{alert.starts_at}"[:200],
            )
            out.append(await submit(incident))
        return out

    @app.post("/v1/webhooks/slurm", status_code=202, dependencies=[ingest])
    async def slurm(payload: SlurmPayload) -> IncidentOut:
        name = payload.job_name or payload.job_id
        incident = IncidentIn(
            source="slurm",
            external_ref=payload.job_id,
            title=f"Slurm job {name} ended {payload.state} {payload.exit_code}".strip(),
            node=payload.node,
            started_at=payload.started_at,
            ended_at=payload.ended_at,
        )
        return await submit(incident)

    # ------------------------------------------------------------------------ read
    async def load(incident_id: UUID) -> IncidentRow:
        row = await store.get_incident(incident_id)
        if row is None:
            raise HTTPException(404, "no such incident")
        return row

    @app.get("/v1/incidents", dependencies=[viewer])
    async def list_incidents(
        status: State | None = None, limit: Annotated[int, Query(ge=1, le=500)] = 100
    ) -> list[IncidentOut]:
        return [incident_out(r) for r in await store.list_incidents(status, limit)]

    @app.get("/v1/incidents/{incident_id}", dependencies=[viewer])
    async def get_incident(incident_id: UUID) -> IncidentOut:
        out = incident_out(await load(incident_id))
        out.actions = [plain(a) for a in await store.list_actions(incident_id)]
        return out

    @app.get("/v1/incidents/{incident_id}/timeline", dependencies=[viewer])
    async def timeline(incident_id: UUID) -> dict[str, Any]:
        await load(incident_id)
        return await store.timeline(incident_id)

    async def snapshot(incident_id: UUID) -> tuple[str, str]:
        row = await load(incident_id)
        steps = (await store.timeline(incident_id))["steps"]
        keep = ("agent", "state", "round", "ended_at", "error")
        actions = [{"id": str(a.id), "status": a.status} for a in await store.list_actions(incident_id)]
        body = {"status": row.status, "steps": [{k: s[k] for k in keep} for s in steps], "actions": actions}
        return row.status, json.dumps(body)

    @app.get("/v1/incidents/{incident_id}/stream", dependencies=[viewer])
    async def stream(incident_id: UUID, request: Request) -> StreamingResponse:
        await load(incident_id)

        async def events() -> AsyncIterator[str]:
            last, idle = "", 0
            while not await request.is_disconnected():
                status, current = await snapshot(incident_id)
                if current != last:
                    last, idle = current, 0
                    yield f"event: update\ndata: {current}\n\n"
                elif (idle := idle + 1) % 15 == 0:
                    yield ": keep-alive\n\n"
                if status in TERMINAL:
                    yield "event: end\ndata: {}\n\n"
                    return
                await asyncio.sleep(1)

        headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
        return StreamingResponse(events(), media_type="text/event-stream", headers=headers)

    @app.get("/v1/audit", dependencies=[admin])
    async def audit(target: str | None = None) -> list[dict[str, Any]]:
        return [plain(r) for r in await store.audit_entries(target)]

    # -------------------------------------------------------------------- decisions
    async def decide(action_id: UUID, who: Principal, approve: bool, params: dict[str, Any] | None) -> ActionRow:
        row = await store.get_action(action_id)
        if row is None:
            raise HTTPException(404, "no such action")
        dry_run = None
        if params is not None:
            incident = IncidentIn.model_validate((await load(row.incident_id)).payload_json)
            try:
                params = validate_params(row.action_id, params, incident)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            dry_run = CATALOG[row.action_id].dry_run(params)
        try:
            row = await store.decide_action(
                action_id, who.name, approve=approve, new_params=params, dry_run=dry_run
            )
        except Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
        if row.status == "approved":
            await services.actions.publish({"action_row_id": str(action_id), "op": "execute"})
        elif row.status == "rejected":
            await close_if_settled(row.incident_id)
        return row

    async def close_if_settled(incident_id: UUID) -> None:
        statuses = {a.status for a in await store.list_actions(incident_id)}
        if statuses & {"proposed", "approved", "executing"}:
            return
        try:
            if (await load(incident_id)).status == State.AWAITING_APPROVAL:
                await store.move(incident_id, State.CLOSED)
        except StaleWorker:
            log.info("close_raced", incident_id=str(incident_id))

    @app.post("/v1/actions/{action_id}/approve")
    async def approve(action_id: UUID, body: Approval | None = None, who: Principal = approver) -> dict[str, Any]:
        return plain(await decide(action_id, who, True, body.params if body else None))

    @app.post("/v1/actions/{action_id}/reject")
    async def reject(action_id: UUID, who: Principal = approver) -> dict[str, Any]:
        return plain(await decide(action_id, who, False, None))

    @app.post("/v1/actions/{action_id}/rollback", status_code=202)
    async def rollback(action_id: UUID, who: Principal = approver) -> dict[str, str]:
        row = await store.get_action(action_id)
        if row is None or row.status != "executed" or not row.reversible:
            raise HTTPException(409, "only an executed, reversible action can be rolled back")
        await store.audit(who.name, "action.rollback_requested", str(action_id), {})
        await services.actions.publish({"action_row_id": str(action_id), "op": "rollback"})
        return {"status": "requested"}

    @app.post("/v1/incidents/{incident_id}/resolution")
    async def resolve(incident_id: UUID, body: Resolution, who: Principal = approver) -> dict[str, str]:
        """A person confirms what the cause was and what fixed it. This is what feeds memory."""
        row = await load(incident_id)
        if row.status not in TERMINAL:
            raise HTTPException(409, f"incident is {row.status}; finish or reject its actions first")
        summary = ((row.checkpoint_json or {}).get("diagnosis") or {}).get("summary") or row.title
        await KnowledgeBase(store).remember(str(incident_id), body.category, summary, body.fix, who.name)
        await store.audit(who.name, "incident.resolved", str(incident_id), body.model_dump(mode="json"))
        if row.status == State.ESCALATED:
            await store.move(incident_id, State.CLOSED)
        return {"status": "recorded"}

    # ---------------------------------------------------------------------- health
    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz() -> dict[str, str]:
        try:
            async with asyncio.timeout(3):
                await store.ping()
                await services.incidents.ping()
        except Exception as exc:
            raise HTTPException(503, f"not ready: {type(exc).__name__}") from exc
        return {"status": "ready"}

    @app.get("/metrics")
    async def prometheus_metrics() -> Response:
        """Counts only, no incident content. Keep it off the public ingress (see the Helm chart)."""
        metrics.QUEUE_DEPTH.set(await services.incidents.depth())
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    # -------------------------------------------------------------------------- UI
    def ui_user(request: Request) -> Principal | None:
        digest = request.session.get("key_digest")
        return services.keys.lookup_digest(str(digest)) if digest else None

    @app.get("/login", response_class=HTMLResponse, include_in_schema=False)
    async def login_page(request: Request) -> Response:
        return templates.TemplateResponse(request, "login.html", {"error": None})

    @app.post("/login", include_in_schema=False)
    async def login(request: Request, key: Annotated[str, Form()]) -> Response:
        limiter.check(f"login:{request.client.host if request.client else 'unknown'}")
        principal = services.keys.lookup_digest(hash_key(key))
        if principal is None or principal.role < Role.VIEWER:
            context = {"error": "That key is not valid for the web interface."}
            return templates.TemplateResponse(request, "login.html", context, status_code=401)
        # The cookie is signed but readable, so it holds the digest and never the key.
        request.session["key_digest"] = hash_key(key)
        return RedirectResponse("/", status_code=303)

    @app.post("/logout", include_in_schema=False)
    async def logout(request: Request) -> Response:
        request.session.clear()
        return RedirectResponse("/login", status_code=303)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def index(request: Request, status: str | None = None) -> Response:
        user = ui_user(request)
        if user is None:
            return RedirectResponse("/login", status_code=303)
        chosen = status if status in set(State) else None
        context = {
            "user": user,
            "incidents": [incident_out(r) for r in await store.list_incidents(chosen)],
            "counts": await store.status_counts(),
            "states": [s.value for s in State],
            "status": chosen,
        }
        return templates.TemplateResponse(request, "list.html", context)

    @app.get("/incidents/{incident_id}", response_class=HTMLResponse, include_in_schema=False)
    async def incident_page(request: Request, incident_id: UUID) -> Response:
        user = ui_user(request)
        if user is None:
            return RedirectResponse("/login", status_code=303)
        row = await load(incident_id)
        line = await store.timeline(incident_id)
        context = {
            "user": user,
            "can_approve": user.role >= Role.APPROVER,
            "incident": incident_out(row),
            "context": row.checkpoint_json or {},
            "timeline": line,
            "evidence": {e["id"]: e for e in line["evidence"]},
            "actions": [plain(a) for a in await store.list_actions(incident_id)],
            "live": row.status not in TERMINAL,
        }
        return templates.TemplateResponse(request, "incident.html", context)

    return app
