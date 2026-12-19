# Changelog

## 0.1.0 (19 December 2026)

First version.

- Orchestrator state machine with checkpoints, budgets and resume.
- Supervisor, log, metrics, config and knowledge agents, verifier, remediation planner.
- Eight read-only MCP servers with real and recorded backends, and a gated actions server.
- Model gateway with routing, retries, circuit breakers, fallback, metering, recording and replay.
- Approval flow with roles, two-person rule, audit log and rollback. REST API and web UI.
- Incidents from Slurm, Kubernetes pods, Alertmanager, API and command line.
- Benchmark of 31 cases, 5 of them captured from real failures. Evaluation, ablations, external corpus,
  HolmesGPT baseline.
- GPU energy and time attribution per request.
- Docker Compose stack, Helm chart, Slurm jobs for NYU HPC, Grafana dashboard, CI workflow.

Not yet measured: anything with a real language model.
