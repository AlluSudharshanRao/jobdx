"""Circuit breaker, used once per model backend and once per MCP server."""

from __future__ import annotations

import time
from collections.abc import Callable


class CircuitOpen(RuntimeError):
    def __init__(self, name: str) -> None:
        super().__init__(f"circuit open: {name}")
        self.name = name


class CircuitBreaker:
    """Opens after ``threshold`` consecutive failures, lets one probe through after ``cooldown_s``."""

    def __init__(
        self,
        name: str,
        threshold: int = 5,
        cooldown_s: float = 30.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self.threshold = threshold
        self.cooldown_s = cooldown_s
        self._clock = clock
        self._failures = 0
        self._opened_at: float | None = None
        self._probing = False

    @property
    def state(self) -> str:
        if self._opened_at is None:
            return "closed"
        return "half_open" if self._clock() - self._opened_at >= self.cooldown_s else "open"

    def before_call(self) -> None:
        state = self.state
        if state == "open" or (state == "half_open" and self._probing):
            raise CircuitOpen(self.name)
        if state == "half_open":
            self._probing = True

    def success(self) -> None:
        self._failures = 0
        self._opened_at = None
        self._probing = False

    def failure(self) -> None:
        self._failures += 1
        if self._probing or self._failures >= self.threshold:
            self._opened_at = self._clock()
        self._probing = False

    def release(self) -> None:
        """The call ended without saying anything about health (for example it was cancelled)."""
        self._probing = False
