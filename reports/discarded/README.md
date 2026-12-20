# Runs that do not count

Mistakes in our own setup caused these scores. They are kept so that nobody has to take our word for it.

Two HolmesGPT trials on five cases, on 19 December 2026:

| Run | Score | What was wrong |
| --- | --- | --- |
| `20261220-024726-holmesgpt-e2f36c` | 0% | We had not told HolmesGPT the model's limits. It asked for 64,000 output tokens, the server refused every request, and our harness scored the error messages as answers |
| `20261220-025841-holmesgpt-e2f36c` | 20% | We gave it the job's number as `external_ref`, where our own agents read `job_id`. It searched for the job by name and found nothing |

The story is in [the build journal](../../docs/BUILD_JOURNAL.md), problem 14.

The first run on the 11 hard cases, on 20 December 2026. On the GPU node another program already answered on the port
where our model server was to start. Our check that the server was ready passed at once, and that program refused
every request with "Unauthorized". So these runs contain only escalations, and no model was asked:

| Run | Score | What was wrong |
| --- | --- | --- |
| `20261220-230000-hard-vllm-b455c7` | 36.4% | Every request went to someone else's server and was refused. The score is the 4 `unknown` cases |
| `20261220-230018-hard-vllm-single-agent-0ff84b` | 36.4% | The same |
| `20261220-230036-hard-vllm-no-verifier-810c4f` | 36.4% | The same |
| `20261220-230050-hard-vllm-v2-99481f` | 36.4% | The same |

The HolmesGPT run of that job was cancelled before it wrote a report. The story is in the build journal, problem 21.
