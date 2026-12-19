"""Attribute GPU energy and GPU time to individual LLM calls. See docs/energy.md.

The serving GPU runs many requests at once, so a counter difference around one request also
contains its neighbours' energy. We cut time into intervals at every request start and stop, and
split each interval among the requests active in it, in proportion to their token rate. A
request's token rate is only known once it ends, so shares are computed on read.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import httpx

EnergyReader = Callable[[], Awaitable[float | None]]


async def no_energy() -> float | None:
    """Energy is unknown, which is reported as None and never as zero."""
    return None


def nvml_reader(gpu_indices: tuple[int, ...] = (0,)) -> EnergyReader:
    """Read the cumulative counter on this machine, in joules."""
    import pynvml

    pynvml.nvmlInit()
    handles = [pynvml.nvmlDeviceGetHandleByIndex(i) for i in gpu_indices]

    async def read() -> float | None:
        return float(sum(pynvml.nvmlDeviceGetTotalEnergyConsumption(h) for h in handles)) / 1000.0

    return read


def http_reader(url: str, client: httpx.AsyncClient) -> EnergyReader:
    """Read the counter from the node agent on the serving node."""

    async def read() -> float | None:
        try:
            response = await client.get(url, timeout=2.0)
            response.raise_for_status()
            return float(response.json()["energy_j"])
        except (httpx.HTTPError, KeyError, ValueError):
            return None

    return read


@dataclass
class _Request:
    group: str
    started: float
    ended: float | None = None
    tokens: int = 0

    def rate(self) -> float | None:
        if self.ended is None:
            return None
        return max(self.tokens, 1) / max(self.ended - self.started, 1e-6)


@dataclass
class _Interval:
    seconds: float
    energy_j: float | None
    active: tuple[int, ...]


@dataclass
class Share:
    gpu_seconds: float = 0.0
    energy_j: float | None = None


@dataclass
class UsageMeter:
    """One per model backend."""

    read_energy: EnergyReader = no_energy
    clock: Callable[[], float] = time.perf_counter
    _requests: dict[int, _Request] = field(default_factory=dict)
    _active: set[int] = field(default_factory=set)
    _intervals: list[_Interval] = field(default_factory=list)
    _next_id: int = 0
    _last_t: float = 0.0
    _last_e: float | None = None

    async def start(self, group: str) -> int:
        energy = await self.read_energy()
        # No await from here to the end, so interval bookkeeping is atomic in the event loop.
        now = self.clock()
        self._cut(now, energy)
        self._next_id += 1
        self._requests[self._next_id] = _Request(group, now)
        self._active.add(self._next_id)
        return self._next_id

    async def stop(self, request_id: int, tokens_out: int) -> None:
        energy = await self.read_energy()
        now = self.clock()
        self._cut(now, energy)
        request = self._requests[request_id]
        request.ended, request.tokens = now, tokens_out
        self._active.discard(request_id)

    def _cut(self, now: float, energy: float | None) -> None:
        if self._active:
            # Two overlapping reads can arrive out of order; clamp instead of going negative.
            delta = max(0.0, energy - self._last_e) if energy is not None and self._last_e is not None else None
            self._intervals.append(_Interval(max(0.0, now - self._last_t), delta, tuple(self._active)))
        self._last_t = now
        if energy is not None:
            self._last_e = max(energy, self._last_e or 0.0) if self._active else energy
        elif not self._active:
            self._last_e = None

    def share(self, *, request_id: int | None = None, group: str | None = None) -> Share:
        """GPU seconds and joules for one request, or for every request in a group (an incident)."""
        total = Share()
        unknown = False
        seen = False
        for interval in self._intervals:
            rates = {i: self._requests[i].rate() for i in interval.active}
            finished = [r for r in rates.values() if r is not None]
            # A neighbour that is still running has no rate yet; assume it is average.
            filler = sum(finished) / len(finished) if finished else 1.0
            weights = {i: r if r is not None else filler for i, r in rates.items()}
            mine = sum(w for i, w in weights.items() if i == request_id or self._requests[i].group == group) / sum(
                weights.values()
            )
            if mine == 0:
                continue
            seen = True
            total.gpu_seconds += interval.seconds * mine
            if interval.energy_j is None:
                unknown = True
            else:
                total.energy_j = (total.energy_j or 0.0) + interval.energy_j * mine
        if unknown or not seen:
            total.energy_j = None
        return total

    def forget(self, group: str) -> None:
        """Drop finished intervals that no longer matter, so a long-lived worker stays small."""
        if any(self._requests[i].group == group for i in self._active):
            return
        for request in self._requests.values():
            if request.group == group:
                request.group = "\0done"
        live = {i for i, r in self._requests.items() if r.group != "\0done"}
        self._intervals = [iv for iv in self._intervals if any(i in live for i in iv.active)]
        needed = live | self._active | {i for iv in self._intervals for i in iv.active}
        self._requests = {i: r for i, r in self._requests.items() if i in needed}
