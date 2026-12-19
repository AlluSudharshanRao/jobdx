"""Per-incident and per-agent budgets. Exhaustion is an exception, never a silent stop."""

from __future__ import annotations

import time

from pydantic import BaseModel

from clustermedic.config import BudgetLimits


class BudgetExceeded(RuntimeError):
    def __init__(self, resource: str) -> None:
        super().__init__(f"budget exhausted: {resource}")
        self.resource = resource


class Usage(BaseModel):
    """Persisted in the checkpoint so a resumed incident keeps the spend it already made."""

    tool_calls: int = 0
    llm_calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cached: int = 0
    cost_usd: float | None = None
    energy_j: float | None = None
    elapsed_s: float = 0.0
    fallback_calls: int = 0

    @property
    def tokens(self) -> int:
        return self.tokens_in + self.tokens_out

    def add_cost(self, usd: float | None) -> None:
        if usd is not None:
            self.cost_usd = (self.cost_usd or 0.0) + usd


class Budget:
    def __init__(self, limits: BudgetLimits, usage: Usage) -> None:
        self.limits = limits
        self.usage = usage
        self._started = time.monotonic()
        self._base_elapsed = usage.elapsed_s

    def elapsed(self) -> float:
        return self._base_elapsed + time.monotonic() - self._started

    def remaining_s(self) -> float:
        return max(0.0, self.limits.wall_clock_s - self.elapsed())

    def sync_clock(self) -> None:
        self.usage.elapsed_s = self.elapsed()

    def take_llm_call(self, *, may_use_reserve: bool = False) -> None:
        """Reserve one LLM call before making it, so parallel agents cannot overshoot."""
        limit = self.limits.max_llm_calls - (0 if may_use_reserve else self.limits.llm_reserve)
        if self.usage.llm_calls >= limit:
            raise BudgetExceeded("llm_calls")
        if self.usage.tokens >= self.limits.max_tokens:
            raise BudgetExceeded("tokens")
        if self.remaining_s() <= 0:
            raise BudgetExceeded("wall_clock")
        self.usage.llm_calls += 1

    def add_llm_usage(
        self, tokens_in: int, tokens_out: int, cached: int, cost: float | None, fallback: bool
    ) -> None:
        self.usage.tokens_in += tokens_in
        self.usage.tokens_out += tokens_out
        self.usage.tokens_cached += cached
        self.usage.add_cost(cost)
        self.usage.fallback_calls += int(fallback)

    def take_tool_call(self) -> None:
        if self.usage.tool_calls >= self.limits.max_tool_calls:
            raise BudgetExceeded("tool_calls")
        self.usage.tool_calls += 1


class AgentAllowance:
    """The per-agent cap, layered on top of the incident budget."""

    def __init__(self, budget: Budget) -> None:
        self.budget = budget
        self.tool_calls = 0

    def take_tool_call(self) -> None:
        if self.tool_calls >= self.budget.limits.agent_tool_calls:
            raise BudgetExceeded("agent_tool_calls")
        self.budget.take_tool_call()
        self.tool_calls += 1

    @property
    def remaining(self) -> int:
        return self.budget.limits.agent_tool_calls - self.tool_calls
