from __future__ import annotations

import json
from pathlib import Path

import httpx

from bench.harness.runner import run_eval
from bench.mock_llm import create_app
from clustermedic.config import ROOT, ModelConfig
from clustermedic.gateway.client import cache_key


async def test_recorded_responses_are_replayed_before_the_rules(tmp_path: Path) -> None:
    body = {
        "model": "m",
        "messages": [{"role": "user", "content": "x"}],
        "response_format": {"json_schema": {"name": "PlanDraft"}},
    }
    key = cache_key(ModelConfig(backend="", model_id="m"), body)
    entry = {"key": key, "response": {"text": "recorded", "tokens_in": 5, "tokens_out": 1}}
    file = tmp_path / "r.jsonl"
    file.write_text(json.dumps(entry) + "\n")
    transport = httpx.ASGITransport(app=create_app(0, file))
    async with httpx.AsyncClient(transport=transport, base_url="http://m") as client:
        replayed = (await client.post("/v1/chat/completions", json=body)).json()
        assert replayed["choices"][0]["message"]["content"] == "recorded"
        other = (await client.post("/v1/chat/completions", json=body | {"model": "n"})).json()
        assert "assignments" in other["choices"][0]["message"]["content"]


async def test_an_eval_can_be_recorded(tmp_path: Path) -> None:
    out = tmp_path / "rec.jsonl"
    run = await run_eval(ROOT / "configs" / "eval" / "default.yaml", "OOM-01", 1, 1, out)
    assert run.results[0].correct_top1
    assert len(out.read_text().splitlines()) == run.results[0].llm_calls
