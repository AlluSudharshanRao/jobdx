"""Durable work queue on Redis Streams: consumer group, reclaim, dead-letter, depth."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, cast

from redis.asyncio import Redis
from redis.exceptions import ResponseError


@dataclass
class Delivery:
    message_id: str
    payload: dict[str, Any]
    headers: dict[str, str] = field(default_factory=dict)
    attempts: int = 1


class RedisQueue:
    """At-least-once delivery. Handlers must be idempotent, which checkpoints give us."""

    def __init__(
        self,
        redis: Redis,
        stream: str = "clustermedic:incidents",
        group: str = "workers",
        visibility_ms: int = 60_000,
        max_attempts: int = 3,
    ) -> None:
        self.redis = redis
        self.stream = stream
        self.group = group
        self.dead_stream = f"{stream}:dead"
        self.visibility_ms = visibility_ms
        self.max_attempts = max_attempts
        self.on_dead: Callable[[Delivery, str], Awaitable[None]] | None = None

    async def setup(self) -> None:
        try:
            await self.redis.xgroup_create(self.stream, self.group, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def publish(self, payload: dict[str, Any], headers: dict[str, str] | None = None) -> str:
        fields = {"payload": json.dumps(payload), "headers": json.dumps(headers or {})}
        return _text(await self.redis.xadd(self.stream, cast(Any, fields)))

    async def receive(self, consumer: str, block_ms: int = 1000) -> Delivery | None:
        """Prefer work abandoned by a dead consumer, then take new work."""
        return await self._reclaim(consumer) or await self._read_new(consumer, block_ms)

    async def _read_new(self, consumer: str, block_ms: int) -> Delivery | None:
        reply = cast(
            Any,
            await self.redis.xreadgroup(self.group, consumer, {self.stream: ">"}, count=1, block=block_ms or None),
        )
        if not reply:
            return None
        groups = reply.values() if isinstance(reply, dict) else (messages for _name, messages in reply)
        for messages in groups:
            # RESP3 replies nest the message list one level deeper than RESP2 replies.
            if messages and isinstance(messages[0], list) and isinstance(messages[0][0], list | tuple):
                messages = messages[0]
            for message_id, fields in messages:
                return _delivery(message_id, fields, 1)
        return None

    async def _reclaim(self, consumer: str) -> Delivery | None:
        while True:
            reply = cast(
                Any,
                await self.redis.xautoclaim(
                    self.stream, self.group, consumer, min_idle_time=self.visibility_ms, count=1
                ),
            )
            messages = [m for m in reply[1] if m and m[1]]
            if not messages:
                return None
            message_id, fields = messages[0]
            attempts = await self._attempts(_text(message_id))
            delivery = _delivery(message_id, fields, attempts)
            if attempts <= self.max_attempts:
                return delivery
            await self.dead_letter(delivery, f"exceeded {self.max_attempts} attempts")

    async def _attempts(self, message_id: str) -> int:
        pending = cast(Any, await self.redis.xpending_range(self.stream, self.group, message_id, message_id, 1))
        return int(pending[0]["times_delivered"]) if pending else 1

    async def heartbeat(self, consumer: str, message_id: str) -> None:
        """Reset the idle clock so a slow but healthy worker keeps its message."""
        await self.redis.xclaim(
            self.stream, self.group, consumer, min_idle_time=0, message_ids=[message_id], justid=True
        )

    async def ack(self, message_id: str) -> None:
        await self.redis.xack(self.stream, self.group, message_id)
        # Deleting on ack keeps XLEN equal to the real backlog, which backpressure reads.
        await self.redis.xdel(self.stream, message_id)

    async def dead_letter(self, delivery: Delivery, reason: str) -> None:
        fields = {
            "payload": json.dumps(delivery.payload),
            "headers": json.dumps(delivery.headers),
            "reason": reason,
        }
        await self.redis.xadd(self.dead_stream, cast(Any, fields))
        if self.on_dead:
            await self.on_dead(delivery, reason)
        await self.ack(delivery.message_id)

    async def depth(self) -> int:
        return int(await self.redis.xlen(self.stream))

    async def dead_count(self) -> int:
        return int(await self.redis.xlen(self.dead_stream))

    async def ping(self) -> None:
        await self.redis.ping()


def _text(value: Any) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)


def _delivery(message_id: Any, fields: dict[Any, Any], attempts: int) -> Delivery:
    data = {_text(k): _text(v) for k, v in fields.items()}
    return Delivery(
        message_id=_text(message_id),
        payload=json.loads(data["payload"]),
        headers=json.loads(data.get("headers") or "{}"),
        attempts=attempts,
    )
