"""Prometheus metrics. Names follow the build spec."""

from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram

_LATENCY = (0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 40, 60, 90, 120, 240, 300)

INCIDENTS = Counter("incidents_total", "Incidents by the status they reached", ["status"])
INCIDENT_DURATION = Histogram("incident_duration_seconds", "Received to diagnosis", buckets=_LATENCY)
STEP_DURATION = Histogram("agent_step_duration_seconds", "Agent step duration", ["agent"], buckets=_LATENCY)
LLM_TOKENS = Counter("llm_tokens_total", "Tokens by model and direction", ["model", "direction"])
LLM_DURATION = Histogram("llm_request_duration_seconds", "LLM request duration", ["model"], buckets=_LATENCY)
LLM_ERRORS = Counter("llm_errors_total", "LLM errors", ["model", "code"])
TOOL_CALLS = Counter("tool_calls_total", "Tool calls", ["server", "tool", "ok"])
QUEUE_DEPTH = Gauge("queue_depth", "Messages waiting or in progress")
DEAD_LETTERS = Gauge("queue_dead_letters", "Messages in the dead-letter stream")
BUDGET_EXHAUSTED = Counter("budget_exhausted_total", "Budgets exhausted", ["resource"])
COST = Counter("cost_usd_total", "Model cost in USD")
ENERGY = Counter("gpu_energy_joules_total", "GPU energy attributed to LLM calls")
UNSAFE_PROPOSALS = Counter("unsafe_action_proposals_total", "Model action proposals blocked by policy")
