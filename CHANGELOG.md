# Changelog

## 0.2.0 (20 December 2026)

After the first evaluation with a real model.

- Answer forms are explained in the prompt, and every field is required. Prompts version 2.
- A specialist that reports nothing is asked once more.
- The verifier checks each cited line, names lines that speak against a diagnosis, and gives a reason. A doubted
  diagnosis is accepted only if a second round confirms it.
- Energy is read only from the GPUs of the job. With two model servers, each names its own GPU.
- HolmesGPT baseline: real model limits, the same incident text as our agents, time counted from its first model
  request, repeated requests after lost connections, and refused requests are never scored.
- Evaluation: transcripts, a second sample of outside logs, a study and held-back split, and a rehearsal of the Slurm
  job without a cluster (`make rehearse`).
- NYU HPC: the container image is built in a CPU job. All downloads stay in one folder.
- CI: the Trivy action is pinned to a patched release.

Result: 87.1% right, against 62.4% before, and 95.6% against 68.9% on held-back cases. Known regression: on outside
logs, wrong answers that are passed on rose from 3.3% to 24.0%.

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
