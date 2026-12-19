"""Every tool of every read-only server, called over MCP against its fake."""

from __future__ import annotations

import time
from typing import Any

import pytest

from clustermedic.schemas import ToolResult
from clustermedic.tools.toolbox import READ_ONLY_SERVERS, McpTransport

SLURM = {"job_id": "48137", "node": "gn001"}  # OOM-01
POD = {"namespace": "ml-serving", "pod": "vllm-serve-48248"}  # KV-01
CALLS: list[tuple[str, str, dict[str, Any], str]] = [
    ("logs", "search", {"job_id": "48137", "query": "out of memory"}, "log:train.log#L"),
    ("logs", "tail", {"job_id": "48137", "n": 5}, "log:train.log#L"),
    ("logs", "lines", {"job_id": "48137", "file": "train.log", "start": 2, "end": 3}, "log:train.log#L2"),
    ("prometheus", "query_range", {"promql": '{job_id="48137"}'}, "metric:"),
    (
        "prometheus",
        "instant",
        {"promql": 'DCGM_FI_DEV_GPU_UTIL{job_id="48137"}'},
        "metric:DCGM_FI_DEV_GPU_UTIL",
    ),
    ("nvml", "energy_window", {"node": "gn001"}, ""),
    ("nvml", "throttle_reasons", {"node": "gn013"}, "metric:nvml.throttle/gn013#1"),
    ("nvml", "xid_events", {"node": "gn018"}, "metric:nvml.xid/gn018#1"),
    ("slurm", "sacct", {"job_id": "48137"}, "config:sacct#State"),
    ("slurm", "job_script", {"job_id": "48137"}, "config:job_script#L1"),
    ("slurm", "node_state", {"node": "gn001"}, "config:node/gn001#"),
    ("k8s", "get_pod", POD, "config:pod#L"),
    ("k8s", "events", POD, "config:pod_events#L"),
    ("k8s", "logs", POD, "log:pod#L"),
    ("git", "read_file", {"repo": "repo-48211", "path": "configs/ft.yaml"}, "config:git/configs/ft.yaml#L1"),
    ("git", "diff", {"repo": "repo-48211", "ref_a": "HEAD", "ref_b": "HEAD"}, ""),
    ("env", "versions", {"job_id": "48137"}, "config:versions#"),
    ("kb", "search", {"query": "vLLM preempted KV cache space"}, "doc:vllm-kv-cache#"),
]


async def test_the_list_above_covers_every_tool(transport: McpTransport) -> None:
    listed = {s.qualified for s in await transport.list_tools()}
    assert listed == {f"{server}.{tool}" for server, tool, _a, _r in CALLS}
    assert {name.split(".")[0] for name in listed} == READ_ONLY_SERVERS


@pytest.mark.parametrize(("server", "tool", "args", "ref"), CALLS, ids=lambda v: v if isinstance(v, str) else "")
async def test_contract(transport: McpTransport, server: str, tool: str, args: dict[str, Any], ref: str) -> None:
    spec = next(s for s in await transport.list_tools() if s.qualified == f"{server}.{tool}")
    assert spec.description and spec.input_schema["type"] == "object"
    result = await transport.call(server, tool, args, 5)
    assert result.ok, result.error
    assert result.source_ref and result.data is not None
    if ref:
        assert result.data.items and result.data.items[0].ref.startswith(ref)
    size = sum(len(i.text.encode()) + len(i.ref) for i in result.data.items)
    assert size <= 8 * 1024
    assert ToolResult.model_validate(result.model_dump()) == result


@pytest.mark.parametrize(
    ("server", "tool", "args"),
    [
        ("logs", "tail", {"job_id": "nope"}),
        ("logs", "tail", {"job_id": "../../etc/passwd"}),
        ("logs", "lines", {"job_id": "48137", "file": "../case.yaml", "start": 1, "end": 5}),
        ("slurm", "job_script", {"job_id": "1; rm -rf /"}),
        ("git", "read_file", {"repo": "repo-48211", "path": "../../../case.yaml"}),
        ("git", "read_file", {"repo": "repo-48211", "ref": "--output=x", "path": "a"}),
        ("prometheus", "query_range", {"promql": "up"}),
    ],
)
async def test_bad_input_is_an_answer_not_an_outage(
    transport: McpTransport, server: str, tool: str, args: dict[str, Any]
) -> None:
    result = await transport.call(server, tool, args, 5)
    assert not result.ok and (result.error or "").startswith("not_found")


async def test_missing_argument_is_reported(transport: McpTransport) -> None:
    result = await transport.call("logs", "search", {}, 5)
    assert not result.ok and (result.error or "").startswith("invalid")


async def test_catastrophic_regex_is_just_text(transport: McpTransport) -> None:
    started = time.perf_counter()
    await transport.call("logs", "search", {"job_id": "48137", "query": "(a+)+$"}, 5)
    assert time.perf_counter() - started < 3
