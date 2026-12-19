"""Worker process: takes incidents from the queue and drives them with the orchestrator."""

from __future__ import annotations

import asyncio
import contextlib
import os
import socket
from uuid import UUID

from clustermedic.core.orchestrator import Orchestrator
from clustermedic.core.queue import Delivery, RedisQueue
from clustermedic.core.state import WORKER_STATES, State
from clustermedic.db.store import StaleWorker, Store
from clustermedic.observability import metrics
from clustermedic.observability.logging import log


class Worker:
    def __init__(self, queue: RedisQueue, store: Store, orchestrator: Orchestrator, concurrency: int = 2) -> None:
        self.queue = queue
        self.store = store
        self.orchestrator = orchestrator
        self.concurrency = concurrency
        self.name = f"{socket.gethostname()}-{os.getpid()}"
        queue.on_dead = self._escalate_dead

    async def run(self, stop: asyncio.Event) -> None:
        await self.queue.setup()
        async with asyncio.TaskGroup() as group:
            for i in range(self.concurrency):
                group.create_task(self._consume(f"{self.name}-{i}", stop))
            group.create_task(self._maintain(stop))

    async def _consume(self, consumer: str, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                delivery = await self.queue.receive(consumer)
            except Exception as exc:  # Redis is restarting: wait, do not die
                log.warning("queue_unavailable", error=str(exc))
                await asyncio.sleep(1)
                continue
            if delivery:
                await self.handle(consumer, delivery)

    async def handle(self, consumer: str, delivery: Delivery) -> None:
        incident_id = UUID(delivery.payload["incident_id"])
        beat = asyncio.create_task(self._heartbeat(consumer, delivery.message_id))
        try:
            await self.orchestrator.run(incident_id)
        except StaleWorker as exc:
            log.info("superseded", incident_id=str(incident_id), detail=str(exc))
        except LookupError:
            log.error("incident_missing", incident_id=str(incident_id))
        except Exception:
            # No ack: the message is redelivered after the visibility timeout, then dead-lettered.
            log.exception("incident_failed", incident_id=str(incident_id), attempt=delivery.attempts)
            return
        finally:
            beat.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await beat
        await self.queue.ack(delivery.message_id)

    async def _heartbeat(self, consumer: str, message_id: str) -> None:
        while True:
            await asyncio.sleep(self.queue.visibility_ms / 3000)
            with contextlib.suppress(Exception):
                await self.queue.heartbeat(consumer, message_id)

    async def _escalate_dead(self, delivery: Delivery, reason: str) -> None:
        incident_id = UUID(delivery.payload["incident_id"])
        row = await self.store.get_incident(incident_id)
        if row and State(row.status) in WORKER_STATES:
            await self.store.move(incident_id, State.ESCALATED)
            await self.store.audit("worker", "incident.escalated", str(incident_id), {"reason": reason})
        log.error("dead_letter", incident_id=str(incident_id), reason=reason)

    async def _maintain(self, stop: asyncio.Event) -> None:
        """Publish queue gauges, and requeue incidents whose queue message was never written."""
        while not stop.is_set():
            with contextlib.suppress(Exception):
                metrics.QUEUE_DEPTH.set(await self.queue.depth())
                metrics.DEAD_LETTERS.set(await self.queue.dead_count())
                await self.requeue_lost()
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 10)

    async def requeue_lost(self, older_than_s: float | None = None) -> int:
        """The API commits the incident and then publishes. A crash in between would strand it."""
        limits = self.orchestrator.config.budgets
        age = older_than_s if older_than_s is not None else limits.wall_clock_s + 60
        if await self.queue.depth() > 0:
            return 0  # still working through a backlog, so age alone proves nothing
        lost = await self.store.stuck_incidents([*WORKER_STATES], age)
        for incident_id in lost:
            await self.queue.publish({"incident_id": str(incident_id)})
            log.warning("requeued_lost_incident", incident_id=str(incident_id))
        return len(lost)
