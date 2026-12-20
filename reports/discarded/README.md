# Runs that do not count

Both are HolmesGPT trials on five cases, on 19 December 2026. Mistakes in our own setup caused both scores. They are
kept so that nobody has to take our word for it.

| Run | Score | What was wrong |
| --- | --- | --- |
| `20261220-024726-holmesgpt-e2f36c` | 0% | We had not told HolmesGPT the model's limits. It asked for 64,000 output tokens, the server refused every request, and our harness scored the error messages as answers |
| `20261220-025841-holmesgpt-e2f36c` | 20% | We gave it the job's number as `external_ref`, where our own agents read `job_id`. It searched for the job by name and found nothing |

The story is in [the build journal](../../docs/BUILD_JOURNAL.md), problem 14.
