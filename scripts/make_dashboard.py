"""Generate deploy/grafana/dashboards/clustermedic.json. Edit the list below, not the JSON."""

import json
from pathlib import Path

P50, P95 = (
    "histogram_quantile(0.5, sum by (le{l}) (rate({m}_bucket[5m])))",
    "histogram_quantile(0.95, sum by (le{l}) (rate({m}_bucket[5m])))",
)


def q(template: str, metric: str, label: str = "") -> str:
    return template.replace("{l}", f", {label}" if label else "").replace("{m}", metric)


# title, unit, [(query, legend)]
PANELS = [
    ("Incidents by status", "short", [("sum by (status) (incidents_total)", "{{status}}")]),
    ("Queue depth and dead letters", "short", [("queue_depth", "queue"), ("queue_dead_letters", "dead letters")]),
    (
        "Time to diagnosis",
        "s",
        [(q(P50, "incident_duration_seconds"), "p50"), (q(P95, "incident_duration_seconds"), "p95")],
    ),
    ("Agent step duration, p95", "s", [(q(P95, "agent_step_duration_seconds", "agent"), "{{agent}}")]),
    (
        "Tokens per second",
        "short",
        [("sum by (model, direction) (rate(llm_tokens_total[5m]))", "{{model}} {{direction}}")],
    ),
    ("LLM request duration, p95", "s", [(q(P95, "llm_request_duration_seconds", "model"), "{{model}}")]),
    (
        "Cost per incident",
        "currencyUSD",
        [("sum(increase(cost_usd_total[1h])) / sum(increase(incident_duration_seconds_count[1h]))", "USD")],
    ),
    (
        "GPU energy per incident",
        "joule",
        [("sum(increase(gpu_energy_joules_total[1h])) / sum(increase(incident_duration_seconds_count[1h]))", "J")],
    ),
    (
        "LLM errors by backend model",
        "short",
        [("sum by (model, code) (rate(llm_errors_total[5m]))", "{{model}} {{code}}")],
    ),
    ("Failed tool calls", "short", [('sum by (server) (rate(tool_calls_total{ok="False"}[5m]))', "{{server}}")]),
    (
        "Budgets exhausted, unsafe proposals blocked",
        "short",
        [
            ("sum by (resource) (budget_exhausted_total)", "{{resource}}"),
            ("unsafe_action_proposals_total", "blocked proposals"),
        ],
    ),
    ("vLLM KV-cache use", "percentunit", [("vllm:kv_cache_usage_perc", "used")]),
    (
        "vLLM requests",
        "short",
        [("vllm:num_requests_running", "running"), ("vllm:num_requests_waiting", "waiting")],
    ),
    ("vLLM time to first token, p95", "s", [(q(P95, "vllm:time_to_first_token_seconds"), "p95")]),
]
panels = []
for i, (title, unit, queries) in enumerate(PANELS):
    panels.append(
        {
            "id": i + 1, "type": "timeseries", "title": title,
            "datasource": {"type": "prometheus", "uid": "prometheus"},
            "gridPos": {"h": 8, "w": 12, "x": 12 * (i % 2), "y": 8 * (i // 2)},
            "fieldConfig": {"defaults": {"unit": unit, "min": 0}, "overrides": []},
            "targets": [{"refId": chr(65 + n), "expr": e, "legendFormat": legend} for n, (e, legend) in enumerate(queries)],
        }
    )  # fmt: skip
dashboard = {
    "uid": "clustermedic",
    "title": "ClusterMedic",
    "schemaVersion": 39,
    "refresh": "10s",
    "time": {"from": "now-1h", "to": "now"},
    "panels": panels,
}
out = Path(__file__).resolve().parents[1] / "deploy" / "grafana" / "dashboards" / "clustermedic.json"
out.write_text(json.dumps(dashboard, indent=1) + "\n", encoding="utf-8", newline="\n")
