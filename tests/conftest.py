from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from typing import Any

import fakeredis
import httpx
import pytest

from bench.harness.scoring import CaseSpec, load_cases
from bench.mock_llm import ANSWERS
from clustermedic.config import ROOT, AppConfig, load_config
from clustermedic.core.orchestrator import Orchestrator
from clustermedic.core.queue import RedisQueue
from clustermedic.db.store import Store
from clustermedic.gateway.client import ModelGateway
from clustermedic.kb.retrieval import KnowledgeBase
from clustermedic.tools.toolbox import McpTransport, ToolTransport
from mcp_servers.launch import fake_servers

# A fake model: gets the schema name and the user prompt, returns the JSON the model would return.
Brain = Callable[[str, str], Any]


def keyword_brain(schema: str, prompt: str) -> Any:
    return ANSWERS[schema](prompt)


def llm_client(brain: Brain = keyword_brain) -> httpx.AsyncClient:
    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        schema = body["response_format"]["json_schema"]["name"]
        prompt = "\n".join(m["content"] for m in body["messages"] if m["role"] == "user")
        answer = brain(schema, prompt)
        if isinstance(answer, httpx.Response):
            return answer
        text = answer if isinstance(answer, str) else json.dumps(answer)
        usage = {"prompt_tokens": 100, "completion_tokens": 20}
        return httpx.Response(200, json={"choices": [{"message": {"content": text}}], "usage": usage})

    return httpx.AsyncClient(transport=httpx.MockTransport(handle))


async def no_sleep(_seconds: float) -> None:
    return None


@pytest.fixture
async def store() -> AsyncIterator[Store]:
    async with Store.temporary() as s:
        yield s


@pytest.fixture
def config() -> AppConfig:
    return load_config(ROOT / "configs" / "app.yaml")


@pytest.fixture
async def transport(store: Store) -> McpTransport:
    kb = KnowledgeBase(store)
    await kb.load_runbooks(ROOT / "docs" / "runbooks")
    return McpTransport(fake_servers(kb))


@pytest.fixture
def make(store: Store, config: AppConfig, transport: McpTransport) -> Callable[..., Orchestrator]:
    def build(brain: Brain = keyword_brain, tools: ToolTransport | None = None, **overrides: Any) -> Orchestrator:
        cfg = config.model_copy(update=overrides)
        gateway = ModelGateway(cfg.gateway, recorder=store, client=llm_client(brain), sleep=no_sleep)
        return Orchestrator(store, gateway, tools or transport, cfg)

    return build


@pytest.fixture
def queue() -> RedisQueue:
    return RedisQueue(fakeredis.FakeAsyncRedis(), visibility_ms=50, max_attempts=2)


@pytest.fixture(scope="session")
def cases() -> dict[str, CaseSpec]:
    return {c.id: c for c in load_cases(ROOT / "bench" / "cases")}
