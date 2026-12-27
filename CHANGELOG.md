# Changelog

## Unreleased

- The project is under the MIT licence.

## 0.3.0 (27 December 2026)

The first published release.

### Since the evaluation of version 3

- **Renamed** from ClusterMedic to JobDx: the old name was taken on GitHub. The command is `jobdx`, environment
  variables start with `JOBDX_`. Reports, benchmark data and the prompts of versions 1 to 3 keep the old name.
- Eleven harder cases in `bench/cases_hard/`, kept apart from the first 31: no log line names the cause, the words point
  to a wrong cause, or the cause is not in our list. `jobdx eval --hard`, and `HARD=1` for the Slurm job.
- **Fixed:** on a shared GPU node, a job could send its requests to another user's server on the same port. Each job now
  picks free ports, and refuses a port that already answers.
- A demo GIF and an architecture image in `docs/img/`.
- Costs at $1.55 per GPU hour, the median on-demand price of an L40S in December 2026, instead of $1. Reports were
  written at $1, and the documents show their costs times 1.55. The price is no longer part of the config hash, so all
  hashes changed once.
- **Fixed:** HolmesGPT's answer `unknown` counted as a wrong answer passed on, because it has no escalation step. It now
  counts as escalated, as ours does. Its figures on the 31 cases fall by 1 to 5 points.
- **Fixed:** the Helm chart pointed at an image that exists only on the development machine. It now uses the published one.

Result on the hard cases: version 3 is right in 69.7% and passes on 3.0% wrong answers. Keyword rules 63.6% and 0%,
HolmesGPT 45.5% and 36.4%.

### Prompts version 3 (20 December 2026)

After the overconfidence of version 2 on outside logs.

- Prompts version 3: each category says what does not belong to it, and `unknown` is a right answer, not a defeat.
- Switches for experiments: `pipeline.second_look`, `pipeline.blind_check` and `prompt_overrides`.
- Outside logs: the line that names the injected failure is removed, and there is a third sample.
- **Fixed:** a diagnosis could be accepted when the verifier had dropped its last line of evidence and only runbooks, or
  nothing, remained. It is now refused. Found in the results of version 3, which were measured before this fix.
- Drafts of a blog post and a LinkedIn post.

Result: 89.2% right and 1.1% wrong and passed on, on our cases. On unseen outside logs 83.3% and 12.7%, against 74.7% and
22.0% for version 2 and 75.3% and 8.7% for version 1. Known loss: 86.7% on held-back cases, against 95.6%.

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
