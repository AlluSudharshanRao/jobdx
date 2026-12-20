"""A CPU-only, OpenAI-compatible stand-in for the model server.

It is a small keyword classifier, NOT a language model. It reads only the prompt it is sent, never
a case's label. It exists so that CI, the demo and load tests exercise the real pipeline without a
GPU. Scores produced with it measure the plumbing and a keyword baseline, not agent quality.

If ``MOCK_LLM_RECORDINGS`` names a JSONL file written by ``clustermedic eval --record``, calls found
there are answered with the recorded response of a real model instead.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from clustermedic.config import ModelConfig
from clustermedic.gateway.client import cache_key

MODEL_ID = "mock-rules-v1"
_LINE = re.compile(r"^\s*\[([A-Z]\d+)\] (\S+) \| (.*)$", re.M)
SEARCH = "error|exception|traceback|warn|timeout|timed out|killed|refused|denied|no space|xid|mismatch|preempt"

# (category, weight, pattern). Root errors weigh more than the errors they usually cause.
RULES: list[tuple[str, float, str]] = [
    ("cuda_oom_batch", 3, r"CUDA out of memory|OutOfMemoryError"),
    ("cuda_oom_batch", 2, r"batch[-_ ]size\W+(?:6[4-9]|[7-9]\d|\d{3,})\b"),
    (
        "cuda_oom_seq_len",
        2,
        r"(?:max[-_]seq[-_]len|seq[-_]len(?:gth)?|block_size)\W+(?:1[6-9]|[2-9]\d|\d{3})\d{3}\b",
    ),
    ("cuda_oom_seq_len", 2, r"gradient[-_]checkpointing\W+(?:false|off|0)\b"),
    ("cuda_oom_seq_len", 2.5, r"CUDA out of memory|OutOfMemoryError"),
    (
        "vllm_kv_cache_exhausted",
        4,
        r"preempt\w* .*KV cache|not enough KV cache|No available memory for the cache blocks",
    ),
    ("vllm_kv_cache_exhausted", 2, r"vllm:(?:gpu|kv)_cache_usage_perc.* max=(?:1\b|0\.9[5-9])"),
    (
        "nccl_timeout",
        2.5,
        r"Watchdog caught collective operation timeout|ProcessGroupNCCL.*tim(?:ed ?out|eout)",
    ),
    ("nccl_timeout", 2, r"NCCL WARN .*(?:socket|connect|bootstrap)"),
    (
        "cuda_driver_mismatch",
        5,
        r"driver on your system is too old|driver version is insufficient|unsatisfied condition: cuda",
    ),
    (
        "library_abi_mismatch",
        5,
        r"undefined symbol|binary incompatibility|compiled (?:using|against) (?:NumPy|PyTorch|torch)|compiled with CUDA",
    ),
    (
        "dataloader_stall",
        4,
        r"DataLoader worker .*(?:killed|exited)|DataLoader timed out|insufficient shared memory",
    ),
    ("disk_full", 5, r"No space left on device|Disk quota exceeded"),
    (
        "power_or_thermal_throttling",
        4,
        r"reason=(?:sw_power_cap|hw_thermal_slowdown|sw_thermal_slowdown|hw_slowdown)",
    ),
    (
        "bad_parallelism_config",
        5,
        r"tensor_parallel_size.*(?:larger|greater|exceed|divisible)|(?:divisible by|exceeds).*(?:tensor_parallel|world size|GPUs)|invalid device ordinal",
    ),
    (
        "permission_or_path",
        5,
        r"Permission denied|No such file or directory|FileNotFoundError|Read-only file system",
    ),
    (
        "gpu_hardware_fault",
        6,
        r"\bxid[=: (]+\w*[:)]?.*\d|fallen off the bus|uncorrectable ECC|double[- ]bit ECC",
    ),
    (
        "data_source_unreachable",
        4,
        r"Max retries exceeded|Name or service not known|Temporary failure in name resolution|Could not connect to the endpoint|Connection refused",
    ),
    ("cpu_bound_input_pipeline", 2.5, r"node_cpu_utilisation.* mean=(?:9\d|100)"),
    ("cpu_bound_input_pipeline", 1.5, r"DCGM_FI_DEV_GPU_UTIL.* mean=(?:\d|[12]\d|3[0-5])(?:\.\d+)? "),
]
COMPILED = [(c, w, re.compile(p, re.I)) for c, w, p in RULES]
SIBLINGS = {
    "cuda_oom_batch": ["cuda_oom_seq_len", "vllm_kv_cache_exhausted"],
    "cuda_oom_seq_len": ["cuda_oom_batch", "vllm_kv_cache_exhausted"],
    "nccl_timeout": ["gpu_hardware_fault", "bad_parallelism_config"],
    "cuda_driver_mismatch": ["library_abi_mismatch", "gpu_hardware_fault"],
    "library_abi_mismatch": ["cuda_driver_mismatch", "permission_or_path"],
    "dataloader_stall": ["cpu_bound_input_pipeline", "data_source_unreachable"],
    "cpu_bound_input_pipeline": ["dataloader_stall", "power_or_thermal_throttling"],
}
FIXES: dict[str, dict[str, Any]] = {
    "cuda_oom_batch": {"batch_size": 8, "gradient_accumulation_steps": 8},
    "cuda_oom_seq_len": {"gradient_checkpointing": True, "max_seq_len": 4096},
    "vllm_kv_cache_exhausted": {"gpu_memory_utilization": 0.9, "max_num_seqs": 64},
    "dataloader_stall": {"num_workers": 2, "shm_size_gb": 16},
    "cpu_bound_input_pipeline": {"cpus_per_task": 16, "num_workers": 12},
}
THRESHOLD = 2.5

Lines = list[tuple[str, str, str]]


def evidence_lines(text: str) -> Lines:
    return list(dict.fromkeys(_LINE.findall(text)))


def matches(text: str) -> dict[str, float]:
    found: dict[str, float] = defaultdict(float)
    for category, weight, pattern in COMPILED:
        if pattern.search(text):
            found[category] = max(found[category], weight)
    return found


def score(lines: Lines) -> tuple[dict[str, float], dict[str, list[str]]]:
    """Each rule counts once per category, however many lines repeat it."""
    totals: dict[str, float] = defaultdict(float)
    cites: dict[str, list[str]] = defaultdict(list)
    usable = [(a, ref, text) for a, ref, text in lines if not ref.startswith("doc:")]
    for category, weight, pattern in COMPILED:
        hit = [a for a, _ref, text in usable if pattern.search(text)]
        if hit:
            totals[category] += weight
            cites[category] += hit
    return totals, {c: list(dict.fromkeys(v)) for c, v in cites.items()}


def ranked(totals: dict[str, float]) -> list[str]:
    return sorted(totals, key=lambda c: (-totals[c], c))


def plan(text: str) -> dict[str, Any]:
    guesses = ranked(matches(text))[:5]
    question = "What is the earliest evidence of the root cause?"
    agents = ("log", "metrics", "config", "knowledge")
    return {"hypotheses": guesses, "assignments": [{"agent": a, "question": question} for a in agents]}


def turn(text: str) -> dict[str, Any]:
    can_search = "- logs.search(" in text and 'tool="logs.search"' not in text
    if can_search and "No more tool calls are possible" not in text:
        call = {"tool": "logs.search", "args": {"query": SEARCH}}
        return {"reasoning": "Search for errors first.", "tool_calls": [call], "findings": [], "done": False}
    totals, cites = score(evidence_lines(text))
    findings = [
        {
            "claim": f"Evidence consistent with {c}.",
            "cites": cites[c][:4],
            "confidence": min(0.9, totals[c] / 6),
        }
        for c in ranked(totals)[:4]
    ]
    return {"reasoning": "Keyword rules applied.", "tool_calls": [], "findings": findings, "done": True}


def diagnose(text: str) -> dict[str, Any]:
    totals, cites = score(evidence_lines(text))
    order = ranked(totals)
    clear = bool(order) and totals[order[0]] >= THRESHOLD
    if len(order) > 1 and totals[order[0]] - totals[order[1]] < 0.5:
        clear = False
    best = order[0] if clear else "unknown"
    others = [c for c in [*order, *SIBLINGS.get(best, [])] if c != best]
    alternatives = [
        {"category": c, "why_less_likely": "Fewer matching signals."} for c in list(dict.fromkeys(others))[:2]
    ]
    return {
        "summary": f"Keyword rules point to {best}." if clear else "No single cause stands out.",
        "causal_chain": [],
        "category": best,
        "cites": cites.get(best, [])[:5],
        "confidence": min(0.95, totals[best] / 7) if clear else 0.2,
        "alternatives": alternatives,
    }


def review(text: str) -> dict[str, Any]:
    under_review = re.search(r"Diagnosis under review: (\w+)", text)
    category = under_review.group(1) if under_review else "unknown"
    block = text.split('tool="evidence.fetch"', 1)[-1].split("</tool_output>", 1)[0]
    lines = evidence_lines(block)
    bad = [alias for alias, _ref, line in lines if category not in matches(line)]
    ok = len(bad) < len(lines)
    reason = "Cited lines match the category." if ok else "No cited line matches the category."
    checks = [
        {"cite": a, "shows": "Compared with the rules.", "supports": a not in bad} for a, _ref, _line in lines
    ]
    return {
        "checks": checks[:8],
        "contradicted_by": [],
        "reason": reason,
        "decision": "accept" if ok else "reject",
        "followups": [],
    }


def read(text: str) -> dict[str, Any]:
    return {"failure": "Keyword rules applied.", "category": diagnose(text)["category"]}


def remediate(text: str) -> dict[str, Any]:
    found = re.search(r"Accepted diagnosis: (\w+)", text)
    category = found.group(1) if found else "unknown"
    ticket = {
        "action_id": "open_ticket",
        "params": {"title": f"{category} needs attention"},
        "rationale": "A person should apply this fix.",
    }
    if category not in FIXES:
        return {"actions": [ticket]}
    change = {
        "action_id": "requeue_with",
        "params": {"overrides": FIXES[category]},
        "rationale": "Smallest change.",
    }
    return {"actions": [change]}


ANSWERS = {
    "PlanDraft": plan,
    "AgentTurnDraft": turn,
    "DiagnosisDraft": diagnose,
    "VerdictDraft": review,
    "ReadingDraft": read,
    "RemediationDraft": remediate,
}


def create_app(latency_s: float | None = None, recordings: Path | None = None) -> FastAPI:
    delay = latency_s if latency_s is not None else float(os.environ.get("MOCK_LLM_LATENCY_S", "0"))
    source = recordings or (Path(p) if (p := os.environ.get("MOCK_LLM_RECORDINGS")) else None)
    recorded: dict[str, dict[str, Any]] = {}
    if source:
        for line in source.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            recorded[entry["key"]] = entry["response"]
    app = FastAPI(title="ClusterMedic mock LLM")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/models")
    async def models() -> dict[str, Any]:
        return {"object": "list", "data": [{"id": "mock-rules-v1", "object": "model", "max_model_len": 32768}]}

    @app.post("/v1/chat/completions")
    async def chat(request: Request) -> dict[str, Any]:
        body = await request.json()
        await asyncio.sleep(delay)
        key = cache_key(ModelConfig(backend="", model_id=body["model"]), body)
        prompt = "\n".join(m["content"] for m in body["messages"])
        if key in recorded:
            hit = recorded[key]
            text, tokens_in, tokens_out = hit["text"], hit["tokens_in"], hit["tokens_out"]
        else:
            user = "\n".join(m["content"] for m in body["messages"] if m["role"] == "user")
            schema = ((body.get("response_format") or {}).get("json_schema") or {}).get("name")
            if schema not in ANSWERS:
                raise HTTPException(400, f"the mock model has no answer for the schema {schema}")
            text = json.dumps(ANSWERS[schema](user))
            tokens_in, tokens_out = len(prompt) // 4, len(text) // 4  # rough estimate, not a tokenizer
        return {
            "model": body["model"],
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": tokens_in, "completion_tokens": tokens_out},
        }

    return app
