# ClusterMedic

ClusterMedic investigates failed or slow GPU training and inference jobs, finds the root cause with cited
evidence, and proposes a fix that a person approves.

It is specific to GPU and ML jobs, measured on a labelled benchmark, and built to report accuracy, time, cost and
GPU energy per incident on self-served open models.

**Status:** the system works end to end. Version 1 was tested with a real model on 19 December 2026, and the test
found a serious error in it. Version 2 fixes that error and meets the accuracy targets on our cases. **On logs from
another project it passes on far more wrong answers than version 1**, so it is not ready for unattended use.

## Results

Qwen2.5-14B-Instruct on one NVIDIA L40S, 31 cases, each three times, four incidents at a time. Version 2 was written after studying failures
in 16 cases. The other 15 were held back to test it.

| | Version 2, team | Version 2, one agent | Version 1, team | HolmesGPT 0.50.0 |
| --- | --- | --- | --- | --- |
| Right cause, first answer | 87.1% | 82.8% | 62.4% | 75.3% |
| Right cause in the top three | 95.7% | 93.5% | 79.6% | 91.4% |
| Wrong, and not escalated | 4.3% | 9.7% | 2.2% | 24.7% |
| **15 held-back cases only:** right cause | 95.6% | 80.0% | 68.9% | 68.9% |
| **15 held-back cases only:** wrong, not escalated | 0.0% | 13.3% | 0.0% | 31.1% |
| Evidence precision | 73.8% | 70.9% | 49.6% | not measured |
| Time to diagnosis, median / p95 | 57.8 s / 178.3 s | 24.2 s / 102.8 s | 40.6 s / 79.3 s | 9.6 s / 58.3 s |
| Tokens per incident | 37,946 | 12,688 | 18,316 | 15,439 |
| Cost per incident, at $1 per GPU hour | $0.0059 | $0.0031 | $0.0038 | $0.0028 |
| GPU energy per incident | 6,376 J | 3,197 J | 4,280 J | 2,788 J |
| Run ID | `20261220-035432-vllm-638598` | `20261220-042105-vllm-single-agent-e9ec20` | `20261220-023508-vllm-e2f36c` | `20261220-035313-holmesgpt-638598` |

- **The fix worked.** On the held-back cases accuracy rose from 68.9% to 95.6%, with no wrong answer passed on.
- **Team or one agent is not settled.** The team is 4.3 points ahead over all cases, which is within chance for 31
  cases, and 15.6 points ahead on the held-back ones. It costs about twice as much.
- **Keyword rules still score higher (93.5%)**, though their author also wrote 26 of the 31 cases.

### Logs that we did not write

| 150 logs each | Right, first sample | Right, second sample | Wrong and passed on, first | Wrong and passed on, second |
| --- | --- | --- | --- | --- |
| Version 1 | 68.7% | 74.0% | 5.3% | 3.3% |
| Version 2 | 71.3% | 72.7% | **19.3%** | **24.0%** |
| Always answering `unknown` | 73.3% | 73.3% | 0% | 0% |

Version 2 answers more often when it should say `unknown`. Run IDs of version 2: `20261220-043835-gpualert-vllm-638598` and `20261220-050513-gpualert-fresh-vllm-638598`.

### Switching parts off

| Version 2 | Full team | Without verifier | Without knowledge agent | One agent | Small and large model |
| --- | --- | --- | --- | --- | --- |
| Right cause, first answer | 87.1% | 90.3% | 91.4% | 82.8% | 81.7% |
| Wrong, and not escalated | 4.3% | 9.7% | 4.3% | 9.7% | 12.9% |
| Tokens per incident | 37,946 | 22,006 | 32,677 | 12,688 | 46,320 |
| Cost per incident | $0.0059 | $0.0036 | $0.0056 | $0.0031 | $0.0082 |

With 31 cases, none of these differences in accuracy between the full team and its variants is larger than chance.
Run IDs, after the full team: `20261220-041300-vllm-no-verifier-2fd2a0`, `20261220-043317-vllm-no-knowledge-d58b00`,
`20261220-042105-vllm-single-agent-e9ec20`, `20261220-043257-vllm-routed-ec6d9f`.

## Results of version 1

Qwen2.5-14B-Instruct on one NVIDIA L40S, 31 cases, each three times, four incidents at a time.

| | Team of agents | One agent | HolmesGPT 0.50.0 | Keyword rules |
| --- | --- | --- | --- | --- |
| Right cause, first answer | 62.4% | 82.8% | 74.2% | 93.5% |
| Right cause in the top three | 79.6% | 90.3% | 88.2% | 93.5% |
| Wrong, and not escalated | 2.2% | 6.5% | 25.8% | 0.0% |
| Time to diagnosis, median / p95 | 40.6 s / 79.3 s | 14.7 s / 59.7 s | 9.4 s / 35.8 s | not meaningful |
| Tokens per incident | 18,316 | 7,477 | 15,075 | not meaningful |
| Cost per incident, at $1 per GPU hour | $0.0038 | $0.0019 | $0.0022 | not measured |
| GPU energy per incident | 4,280 J | 2,055 J | 2,164 J | not measured |
| Run ID | `20261220-023508-vllm-e2f36c` | `20261220-033231-vllm-single-agent-7c79bf` | `20261220-030850-holmesgpt-e2f36c` | `20261219-225432-default-4b996c` |

- **One agent beat the team, and HolmesGPT beat the team.** Findings were lost on the way between our agents. How that
  happened is in [the build journal](docs/BUILD_JOURNAL.md), problem 15.
- **The verifier does what it is for.** Without it, accuracy is the same and 28.0% of the answers are wrong and passed
  on, instead of 2.2%.
- **Keyword rules score highest.** The same author wrote the rules and 26 of the 31 cases, so this number flatters
  them. It also says that most of these failures name themselves.

### Switching parts off

| | Full team | Without verifier | Without knowledge agent | One agent | Small and large model |
| --- | --- | --- | --- | --- | --- |
| Right cause, first answer | 62.4% | 62.4% | 58.1% | 82.8% | 37.6% |
| Wrong, and not escalated | 2.2% | 28.0% | 0.0% | 6.5% | 1.1% |
| Tokens per incident | 18,316 | 11,625 | 15,757 | 7,477 | 16,767 |
| Cost per incident | $0.0038 | $0.0028 | $0.0035 | $0.0019 | $0.0041 |

Run IDs: `20261220-023508-vllm-e2f36c`, `20261220-025645-vllm-no-verifier-add829`,
`20261220-031242-vllm-no-knowledge-fb9cb0`, `20261220-033231-vllm-single-agent-7c79bf`,
`20261220-024843-vllm-routed-fd3f33`.

### Logs that we did not write

| 150 logs each | First sample | Second sample |
| --- | --- | --- |
| Version 1, team of agents | 68.7% | 74.0% |
| Always answering `unknown` | 73.3% | 73.3% |
| Keyword rules | 99.3% | 100.0% |
| Run IDs | `20261220-024109-gpualert-vllm-e2f36c`, `20261219-225843-gpualert-default-4b996c` | `20261220-031932-gpualert-fresh-vllm-e2f36c`, `20261220-040333-gpualert-fresh-default-4aec7a` |

Eleven of the 15 failure types in these GPUAlert logs are not in our categories, so `unknown` is the right answer for
them. All reports are in [reports/](reports/). Two runs that do not count are kept with the reason in
[reports/discarded/](reports/discarded/).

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
| [Owner tasks](docs/OWNER_TODO.md) | How to repeat the evaluation, and what only the owner can decide |
| [GPU energy](docs/energy.md) | How joules per incident are measured |

## Why several agents?

Specialists keep prompts short and work in parallel, and a separate verifier can disagree with the author. Whether
this beats one agent with all tools is an experiment, not a belief. In version 1 it did not: one agent was right more
often, at half the cost. In version 2 the team is slightly ahead, at twice the cost, and 31 cases are too few to be
sure. The separate verifier clearly prevented wrong answers in version 1. In version 2 its effect is smaller.

## Comparison and related work

The evaluation runs [HolmesGPT](https://github.com/HolmesGPT/holmesgpt) 0.50.0 on the same cases, with the same
model, the same 18 read-only tools and the same metering. HolmesGPT was right more often than version 1 (74.2% against
62.4%) and about four times faster. It has no step that holds back a doubtful answer, so 25.8% of its answers were
wrong and looked like any other. Version 2 is more accurate (87.1% against 75.3%) and passes on fewer wrong answers
(4.3% against 24.7%). HolmesGPT is still about six times faster, at half the cost.

| System | Difference |
| --- | --- |
| HolmesGPT, K8sGPT | General Kubernetes troubleshooting. ClusterMedic covers GPU and ML failures |
| TSGuard, GPUAlert, AMD MaxText-Slurm | Closest in topic. ClusterMedic adds an open benchmark, a verifier and approved actions |

More in [docs/related-work.md](docs/related-work.md).
