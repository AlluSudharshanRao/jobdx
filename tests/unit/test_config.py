from __future__ import annotations

import pytest


def test_a_job_can_move_the_model_server_without_changing_the_config_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    from clustermedic.config import ROOT, load_config

    path = ROOT / "configs" / "eval" / "vllm.yaml"
    before = load_config(path)
    monkeypatch.setenv("CM_VLLM_PORT", "41234")
    moved = load_config(path)
    assert moved.gateway.backends["vllm"].base_url == "http://127.0.0.1:41234/v1"
    assert before.gateway.backends["vllm"].base_url == "http://127.0.0.1:8000/v1"
    assert moved.config_hash() == before.config_hash() == "b455c72025cb"


def test_a_taken_port_is_noticed() -> None:
    import socket

    from bench.harness.holmes import port_is_free

    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        assert not port_is_free(busy.getsockname()[1])
