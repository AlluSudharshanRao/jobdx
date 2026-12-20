"""Small HTTP agent for each GPU node: cumulative energy, throttle history and Xid events.

``GET /energy_total`` is what the model gateway reads around every LLM call.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
from collections import deque
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pynvml
from fastapi import FastAPI, HTTPException

Rows = list[dict[str, Any]]
REASONS = {
    "sw_power_cap": 0x4,
    "hw_slowdown": 0x8,
    "sw_thermal_slowdown": 0x20,
    "hw_thermal_slowdown": 0x40,
    "hw_power_brake": 0x80,
}


@dataclass
class Sample:
    at: datetime
    gpu: int
    energy_j: float
    reasons: int
    clock_mhz: int
    temperature_c: int


def own_gpus() -> list[Any]:
    """The GPUs given to this job. On a shared node NVML can list the neighbours' GPUs as well."""
    everything = [pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(pynvml.nvmlDeviceGetCount())]
    given = [v.strip() for v in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if v.strip()]
    if not given:
        return everything
    return [everything[int(v)] if v.isdigit() else pynvml.nvmlDeviceGetHandleByUUID(v) for v in given]


class Collector:
    def __init__(self, interval_s: float = 1.0, history_s: float = 6 * 3600) -> None:
        pynvml.nvmlInit()
        self.handles = own_gpus()
        self.interval_s = interval_s
        self.samples: deque[Sample] = deque(maxlen=int(history_s / interval_s) * max(1, len(self.handles)))
        self.xids: deque[dict[str, Any]] = deque(maxlen=1000)

    def total_energy_j(self, gpu: int | None = None) -> float:
        handles = self.handles if gpu is None else [self.handles[gpu]]
        return float(sum(pynvml.nvmlDeviceGetTotalEnergyConsumption(h) for h in handles)) / 1000.0

    def sample(self) -> None:
        for i, h in enumerate(self.handles):
            self.samples.append(
                Sample(
                    at=datetime.now(UTC),
                    gpu=i,
                    energy_j=pynvml.nvmlDeviceGetTotalEnergyConsumption(h) / 1000.0,
                    reasons=pynvml.nvmlDeviceGetCurrentClocksEventReasons(h),
                    clock_mhz=pynvml.nvmlDeviceGetClockInfo(h, pynvml.NVML_CLOCK_SM),
                    temperature_c=pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU),
                )
            )

    async def poll(self) -> None:
        while True:
            with contextlib.suppress(pynvml.NVMLError):
                self.sample()
            await asyncio.sleep(self.interval_s)

    async def watch_xids(self) -> None:
        """NVML events are only supported on Linux; elsewhere this returns at once."""
        try:
            events = pynvml.nvmlEventSetCreate()
            for h in self.handles:
                pynvml.nvmlDeviceRegisterEvents(h, pynvml.nvmlEventTypeXidCriticalError, events)
        except pynvml.NVMLError:
            return
        while True:
            try:
                event = await asyncio.to_thread(pynvml.nvmlEventSetWait_v2, events, 1000)
            except pynvml.NVMLError:
                await asyncio.sleep(0.1)
                continue
            gpu = pynvml.nvmlDeviceGetIndex(event.device)
            self.xids.append({"at": datetime.now(UTC).isoformat(), "gpu": gpu, "xid": int(event.eventData)})

    def window(self, gpu: int | None, start: str | None, end: str | None) -> list[Sample]:
        low = datetime.fromisoformat(start) if start else datetime.min.replace(tzinfo=UTC)
        high = datetime.fromisoformat(end) if end else datetime.max.replace(tzinfo=UTC)
        return [s for s in self.samples if low <= s.at <= high and gpu in (None, s.gpu)]

    def energy(self, samples: list[Sample]) -> Rows:
        rows = []
        for gpu in sorted({s.gpu for s in samples}):
            mine = [s for s in samples if s.gpu == gpu]
            seconds = (mine[-1].at - mine[0].at).total_seconds()
            joules = mine[-1].energy_j - mine[0].energy_j
            rows.append({"gpu": gpu, "energy_j": round(joules, 1), "window_s": round(seconds, 1)})
        return rows

    def throttle(self, samples: list[Sample]) -> Rows:
        rows: Rows = []
        for gpu in sorted({s.gpu for s in samples}):
            mine = [s for s in samples if s.gpu == gpu]
            for name, bit in REASONS.items():
                hit = [s for s in mine if s.reasons & bit]
                if hit:
                    rows.append(
                        {
                            "gpu": gpu,
                            "reason": name,
                            "active": f"{100 * len(hit) / len(mine):.0f}%",
                            "min_sm_clock_mhz": min(s.clock_mhz for s in hit),
                            "max_temp_c": max(s.temperature_c for s in hit),
                        }
                    )
        return rows


def create_app(collector: Collector | None = None) -> FastAPI:
    source = collector or Collector()

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        tasks = [asyncio.create_task(source.poll()), asyncio.create_task(source.watch_xids())]
        yield
        for task in tasks:
            task.cancel()

    app = FastAPI(title="ClusterMedic node agent", lifespan=lifespan)

    @app.get("/energy_total")
    async def energy_total(gpu: int | None = None) -> dict[str, float]:
        """Two model servers on one node must each name their own GPU, or both are charged for both."""
        if gpu is not None and not 0 <= gpu < len(source.handles):
            raise HTTPException(404, f"this agent has {len(source.handles)} GPUs")
        return {"energy_j": source.total_energy_j(gpu)}

    @app.get("/energy")
    async def energy(gpu: int | None = None, start: str | None = None, end: str | None = None) -> Rows:
        return source.energy(source.window(gpu, start, end))

    @app.get("/throttle")
    async def throttle(gpu: int | None = None, start: str | None = None, end: str | None = None) -> Rows:
        return source.throttle(source.window(gpu, start, end))

    @app.get("/xid")
    async def xid(gpu: int | None = None, start: str | None = None, end: str | None = None) -> Rows:
        low, high = start or "", end or "9999"
        return [e for e in source.xids if low <= e["at"] <= high and gpu in (None, e["gpu"])]

    return app
