"""The real backends against recorded HTTP replies and a stub command line."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from mcp_servers import real
from mcp_servers.contract import NotFound, Unavailable

POD = {
    "metadata": {"name": "p", "labels": {"app": "vllm"}, "annotations": {"secret": "x"}},
    "spec": {"containers": [{"name": "c", "image": "i", "env": [{"name": "HF_TOKEN", "value": "hunter2"}]}]},
    "status": {"phase": "Failed", "reason": "Evicted"},
}


def client(handler: object) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))  # type: ignore[arg-type]


async def test_prometheus_range_and_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "boom" in str(request.url):
            return httpx.Response(503)
        if "syntax" in str(request.url):
            return httpx.Response(400, text="parse error")
        series = {"metric": {"__name__": "util", "gpu": "0"}, "values": [[1, "10"], [2, "NaN"], [3, "30"]]}
        return httpx.Response(200, json={"data": {"resultType": "matrix", "result": [series]}})

    prom = real.Prometheus("http://prom", client(handler))
    items = await prom.query_range("util", "2026-12-14T08:00:00+00:00", "2026-12-14T09:00:00+00:00", "30s")
    assert items[0].ref == "metric:util{gpu=0}" and "mean=20" in items[0].text
    with pytest.raises(Unavailable):
        await prom.query_range("boom", None, None, "30s")
    with pytest.raises(NotFound):
        await prom.query_range("syntax", None, None, "30s")


async def test_kubernetes_never_returns_env_values() -> None:
    k8s = real.Kubernetes(client(lambda r: httpx.Response(200, json=POD)), "http://k8s")
    text = await k8s.get_pod("ns", "p")
    assert "HF_TOKEN" in text and "hunter2" not in text and "Evicted" in text
    missing = real.Kubernetes(client(lambda r: httpx.Response(404)), "http://k8s")
    with pytest.raises(NotFound):
        await missing.get_pod("ns", "p")
    denied = real.Kubernetes(client(lambda r: httpx.Response(403)), "http://k8s")
    with pytest.raises(Unavailable):
        await denied.events("ns", "p")


async def test_slurm_parses_sacct_and_nodes(tmp_path: Path) -> None:
    stub = tmp_path / "stub.py"
    stub.write_text(
        "import sys\n"
        "if 'sacct' in sys.argv:\n"
        "    print('JobID|State|ExitCode|Reason'); print('7|FAILED|1:0|'); print('7.0|OUT_OF_MEMORY|0:125|')\n"
        "elif 'node' in sys.argv:\n"
        "    print('NodeName=gn1 State=DRAIN Gres=gpu:4 Reason=bad Extra=zzz')\n"
        "else:\n"
        "    sys.exit('slurm_load_jobs error: Invalid job id specified')\n"
    )
    slurm = real.Slurm((sys.executable, str(stub)))
    assert (await slurm.sacct("7"))["7.0"] == "State=OUT_OF_MEMORY ExitCode=0:125"
    assert await slurm.node_state("gn1") == {
        "NodeName": "gn1", "State": "DRAIN", "Gres": "gpu:4", "Reason": "bad",
    }  # fmt: skip
    with pytest.raises(NotFound):
        await slurm.job_script("7")
    with pytest.raises(Unavailable):
        await real.Slurm(("no-such-binary",)).sacct("7")


async def test_command_timeout_is_an_outage() -> None:
    with pytest.raises(Unavailable):
        await real.run(sys.executable, "-c", "import time; time.sleep(30)", timeout_s=0.3)


async def test_files_git_and_versions(tmp_path: Path) -> None:
    (tmp_path / "train_77.out").write_text("hello\n", newline="\n")
    (tmp_path / "77.versions.json").write_text(json.dumps({"torch": "2.6"}))
    assert await real.FileLogs(tmp_path, "*_{job_id}.out").files("77") == {"train_77.out": "hello\n"}
    with pytest.raises(NotFound):
        await real.FileLogs(tmp_path).files("88")
    with pytest.raises(Unavailable):
        await real.FileLogs(tmp_path / "gone").files("77")
    assert await real.FileEnv(tmp_path).versions("77") == {"torch": "2.6"}

    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run(["git", "-C", str(repo), *identity, *args], check=True, capture_output=True)  # noqa: S603, S607

    git("init", "-q")
    (repo / "a.yaml").write_text("batch: 1\n")
    git("add", ".")
    git("commit", "-qm", "one")
    local = real.LocalGit(tmp_path)
    assert (await local.read_file("repo", "HEAD", "a.yaml")).strip() == "batch: 1"
    with pytest.raises(NotFound):
        await local.read_file("repo", "HEAD", "missing.yaml")


async def test_node_agent_rows() -> None:
    agent = real.NodeAgentNvml(client(lambda r: httpx.Response(200, json=[{"gpu": 0, "xid": 79}])))
    assert await agent.events("gn1", "xid", None, None, None) == ["gpu=0 xid=79"]


def test_line_numbers_survive_progress_bars() -> None:
    from clustermedic.schemas import EvidenceKind
    from mcp_servers.contract import lines_as_items

    text = "start\r\n 10%\r 50%\r100% done\nOSError: full\n"
    items = lines_as_items("log:a", text, EvidenceKind.LOG)
    assert [(i.ref, i.text) for i in items] == [
        ("log:a#L1", "start"),
        ("log:a#L2", "100% done"),
        ("log:a#L3", "OSError: full"),
    ]
