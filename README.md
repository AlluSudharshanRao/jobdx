# ClusterMedic

ClusterMedic investigates failed or slow GPU training and inference jobs, finds the root cause with cited
evidence, and proposes a fix that a person approves.

It is specific to GPU and ML jobs, measured on a labelled benchmark, and built to report accuracy, time, cost and
GPU energy per incident on self-served open models.

**Status:** the system works end to end. It has **not** been evaluated with a real language model yet.

## Results

| Metric | ClusterMedic with Qwen2.5-14B on vLLM | Keyword mock, our 31 cases | Keyword mock, 150 GPUAlert logs |
| --- | --- | --- | --- |
| Root cause, top-1 / top-3 | [TBD] | 93.5% / 93.5% | 99.3% / 99.3% |
| Wrong and not escalated | [TBD] | 0.0% | 0.7% |
| Time to diagnosis, p50 / p95 | [TBD] | not meaningful | not meaningful |
| Tokens per incident | [TBD] | not meaningful | not meaningful |
| Cost and GPU energy per incident | [TBD] | not measured | not measured |
| Run ID | [TBD] | `20261219-225432-default-4b996c` | `20261219-225843-gpualert-default-4b996c` |

The mock is a list of keyword rules, not a model. It tests the pipeline and sets the bar that a language model has
to beat. Most failures that print their own name are solved by keywords alone. Config hash of both runs:
`4b996c4316ca`. Reports are in [reports/](reports/).

## How it works

```mermaid
flowchart LR
  A[Slurm, Kubernetes, Alertmanager, API] --> B[API] --> Q[[Queue]] --> S[Supervisor]
  S --> L[Log analyst] & M[Metrics analyst] & C[Config analyst] & K[Knowledge agent]
  L & M & C & K --> D[Diagnosis] --> V{Verifier}
  V -- not convinced --> S
  V -- unknown or rejected twice --> E[Escalate to a person]
  V -- accepted --> R[Proposed fix] --> H{Person approves?} -- yes --> X[Executor]
```

- Agents have read-only tools. They cite evidence by label and cannot write it themselves.
- The verifier reads the cited evidence again before a diagnosis is accepted.
- Actions come from a list of four, apply only to the job in question, and need approval.

## Quick start

Needs Docker, Python 3.12 and [uv](https://docs.astral.sh/uv/). No GPU.

```bash
make install
make demo        # Windows: .\make.ps1 demo
```

This starts the whole system with recorded failures and the mock model, submits three incidents and opens the web
page. Sign in with `CLUSTERMEDIC_API_KEY` from the generated `.env` file. `make eval` runs the benchmark.

## Documentation

| Document | For |
| --- | --- |
| [Project documentation](docs/PROJECT.md) | Running, operating and extending the system |
| [How it was built](docs/BUILD_JOURNAL.md) | Understanding every component, the problems, causes, solutions and findings |
| [Design decisions](docs/DECISIONS.md) | Why it is the way it is |
| [Owner tasks](docs/OWNER_TODO.md) | What is needed for real results |
| [GPU energy](docs/energy.md) | How joules per incident are measured |

## Why several agents?

Specialists keep prompts short and work in parallel, and a separate verifier can disagree with the author. Whether
this beats one agent with all tools is an experiment, not a belief: [TBD]. The runs with the mock cannot answer it,
because the mock never asks for metrics on its own.

## Comparison and related work

The evaluation runs [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) 0.50.0 on the same cases, with the same
model, the same 18 read-only tools and the same metering. Results, including cases where HolmesGPT does better:
[TBD].

| System | Difference |
| --- | --- |
| HolmesGPT, K8sGPT | General Kubernetes troubleshooting. ClusterMedic covers GPU and ML failures |
| TSGuard, GPUAlert, AMD MaxText-Slurm | Closest in topic. ClusterMedic adds an open benchmark, a verifier and approved actions |

More in [docs/related-work.md](docs/related-work.md).
