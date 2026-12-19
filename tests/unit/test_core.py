from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from clustermedic.config import BudgetLimits
from clustermedic.core.breaker import CircuitBreaker, CircuitOpen
from clustermedic.core.budget import AgentAllowance, Budget, BudgetExceeded, Usage
from clustermedic.core.state import TRANSITIONS, WORKER_STATES, IllegalTransition, State, check_transition


def test_every_worker_state_can_reach_a_resting_state() -> None:
    for start in WORKER_STATES:
        seen, frontier = {start}, [start]
        while frontier:
            for target in TRANSITIONS[frontier.pop()] - seen:
                seen.add(target)
                frontier.append(target)
        assert State.ESCALATED in seen
        assert State.ESCALATED in TRANSITIONS[start], "every step needs a way to give up"


def test_nothing_executes_without_waiting_for_approval() -> None:
    sources = {s for s, targets in TRANSITIONS.items() if State.EXECUTING in targets}
    assert sources == {State.AWAITING_APPROVAL}


@given(st.sampled_from(State), st.sampled_from(State))
def test_transitions_match_the_table(a: State, b: State) -> None:
    if b in TRANSITIONS[a]:
        check_transition(a, b)
    else:
        with pytest.raises(IllegalTransition):
            check_transition(a, b)


@given(st.integers(0, 60), st.integers(0, 60))
def test_tool_budget_is_never_exceeded(per_agent: int, per_incident: int) -> None:
    limits = BudgetLimits(max_tool_calls=per_incident, agent_tool_calls=per_agent)
    budget = Budget(limits, Usage())
    for agent in [AgentAllowance(budget) for _ in range(4)]:
        for _ in range(70):
            try:
                agent.take_tool_call()
            except BudgetExceeded:
                break
        assert agent.tool_calls <= per_agent
    assert budget.usage.tool_calls == min(per_incident, 4 * per_agent)


def test_reserve_is_kept_for_synthesis() -> None:
    budget = Budget(BudgetLimits(max_llm_calls=5, llm_reserve=2), Usage())
    for _ in range(3):
        budget.take_llm_call()
    with pytest.raises(BudgetExceeded):
        budget.take_llm_call()
    budget.take_llm_call(may_use_reserve=True)
    budget.take_llm_call(may_use_reserve=True)
    with pytest.raises(BudgetExceeded):
        budget.take_llm_call(may_use_reserve=True)


def test_usage_survives_a_resume() -> None:
    spent = Usage(tool_calls=40, elapsed_s=299)
    budget = Budget(BudgetLimits(), spent)
    assert budget.remaining_s() < 1.1
    with pytest.raises(BudgetExceeded):
        budget.take_tool_call()


def test_breaker_opens_then_lets_one_probe_through() -> None:
    now = [0.0]
    breaker = CircuitBreaker("x", threshold=2, cooldown_s=10, clock=lambda: now[0])
    for _ in range(2):
        breaker.before_call()
        breaker.failure()
    with pytest.raises(CircuitOpen):
        breaker.before_call()
    now[0] = 11
    breaker.before_call()
    with pytest.raises(CircuitOpen):  # only one probe at a time
        breaker.before_call()
    breaker.failure()
    assert breaker.state == "open"
    now[0] = 22
    breaker.before_call()
    breaker.success()
    assert breaker.state == "closed"
    breaker.failure()
    assert breaker.state == "closed"


def test_cancelled_probe_does_not_block_the_next_one() -> None:
    now = [0.0]
    breaker = CircuitBreaker("x", threshold=1, cooldown_s=1, clock=lambda: now[0])
    breaker.before_call()
    breaker.failure()
    now[0] = 2
    breaker.before_call()
    breaker.release()
    breaker.before_call()
