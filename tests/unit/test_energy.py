from __future__ import annotations

import httpx
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from clustermedic.observability.energy import UsageMeter
from mcp_servers import node_agent


class World:
    """A GPU drawing constant power, with a clock the test moves."""

    def __init__(self, watts: float = 100.0) -> None:
        self.now = 0.0
        self.watts = watts

    async def energy(self) -> float | None:
        return self.now * self.watts

    def meter(self) -> UsageMeter:
        return UsageMeter(read_energy=self.energy, clock=lambda: self.now)


async def test_a_lone_request_gets_everything() -> None:
    w = World()
    m = w.meter()
    r = await m.start("a")
    w.now = 2.0
    await m.stop(r, 50)
    assert m.share(request_id=r).energy_j == pytest.approx(200)
    assert m.share(request_id=r).gpu_seconds == pytest.approx(2)


async def test_overlap_is_split_by_token_rate() -> None:
    w = World()
    m = w.meter()
    fast, slow = await m.start("a"), await m.start("b")
    w.now = 1.0
    await m.stop(fast, 300)
    await m.stop(slow, 100)
    assert m.share(group="a").energy_j == pytest.approx(75)
    assert m.share(group="b").energy_j == pytest.approx(25)


async def test_idle_time_between_requests_is_not_charged() -> None:
    w = World()
    m = w.meter()
    r = await m.start("a")
    w.now = 1.0
    await m.stop(r, 10)
    w.now = 100.0
    r = await m.start("b")
    w.now = 101.0
    await m.stop(r, 10)
    assert m.share(group="b").energy_j == pytest.approx(100)


async def test_missing_counter_means_unknown_not_zero() -> None:
    w = World()

    async def broken() -> float | None:
        return None

    m = UsageMeter(read_energy=broken, clock=lambda: w.now)
    r = await m.start("a")
    w.now = 1.0
    await m.stop(r, 10)
    assert m.share(request_id=r).energy_j is None
    assert m.share(request_id=r).gpu_seconds == pytest.approx(1)


@settings(max_examples=60)
@given(st.lists(st.tuples(st.floats(0, 10), st.floats(0.01, 10), st.integers(0, 500)), min_size=1, max_size=8))
async def test_shares_add_up_to_the_energy_used_while_busy(requests: list[tuple[float, float, int]]) -> None:
    w = World()
    m = w.meter()
    events = sorted(
        [(start, 1, i) for i, (start, _d, _t) in enumerate(requests)]
        + [(start + d, 0, i) for i, (start, d, _t) in enumerate(requests)]
    )
    ids: dict[int, int] = {}
    busy, last = 0.0, 0.0
    open_requests = 0
    for at, starting, i in events:
        if open_requests:
            busy += at - last
        last = w.now = at
        if starting:
            ids[i] = await m.start(f"g{i}")
            open_requests += 1
        else:
            await m.stop(ids[i], requests[i][2])
            open_requests -= 1
    total = sum(m.share(group=f"g{i}").energy_j or 0.0 for i in ids)
    assert total == pytest.approx(busy * w.watts, rel=1e-6, abs=1e-6)


async def test_forget_keeps_memory_bounded() -> None:
    w = World()
    m = w.meter()
    for i in range(50):
        r = await m.start(f"g{i}")
        w.now += 1
        await m.stop(r, 5)
        m.forget(f"g{i}")
    assert not m._intervals and not m._requests


@pytest.mark.parametrize(
    ("visible", "expected"),
    [("", ["gpu0", "gpu1", "gpu2"]), ("2", ["gpu2"]), ("0,1", ["gpu0", "gpu1"]), ("GPU-abc", ["uuid:GPU-abc"])],
)
def test_node_agent_leaves_out_the_neighbours_gpus(
    monkeypatch: pytest.MonkeyPatch, visible: str, expected: list[str]
) -> None:
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetCount", lambda: 3)
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetHandleByIndex", lambda i: f"gpu{i}")
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetHandleByUUID", lambda u: f"uuid:{u}")
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", visible)
    assert node_agent.own_gpus() == expected


def test_node_agent_refuses_a_gpu_that_does_not_exist(monkeypatch: pytest.MonkeyPatch) -> None:
    """No energy figure is better than the figure of somebody else's GPU."""
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetCount", lambda: 1)
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetHandleByIndex", lambda i: f"gpu{i}")
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "3")
    with pytest.raises(IndexError):
        node_agent.own_gpus()


async def test_each_model_server_can_read_its_own_gpu(monkeypatch: pytest.MonkeyPatch) -> None:
    joules = {"gpu0": 5_000, "gpu1": 7_000}  # millijoules, as NVML reports them
    monkeypatch.setattr(node_agent.pynvml, "nvmlInit", lambda: None)
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetCount", lambda: 2)
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetHandleByIndex", lambda i: f"gpu{i}")
    monkeypatch.setattr(node_agent.pynvml, "nvmlDeviceGetTotalEnergyConsumption", joules.__getitem__)
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    app = node_agent.create_app(node_agent.Collector())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://agent") as client:
        answers = [await client.get(f"/energy_total{query}") for query in ("", "?gpu=0", "?gpu=1", "?gpu=2")]
    assert [a.json().get("energy_j") for a in answers] == [12.0, 5.0, 7.0, None]
    assert answers[-1].status_code == 404
