# Decision log

One entry per choice that was not obvious. All entries are from 19 and 20 December 2026.
The stories behind many of them are in [BUILD_JOURNAL.md](BUILD_JOURNAL.md).

## Answers to the spec's open questions

| Question | Answer | By |
| --- | --- | --- |
| GPU for real runs | NYU HPC | Owner |
| Model | Qwen2.5-14B-Instruct, revision `cf98f3b3`, Apache 2.0. To be changed if the GPU is smaller | Agent, open to change |
| Live reproduction | Docker containers on the laptop for the first five cases | Agent |
| UI | Server-rendered HTML with 60 lines of plain JavaScript | Agent |
| Slack | Not in this version | Agent |
| Name | Kept for now. Already used by two GitHub repositories | Owner to decide |

## Design

| # | Decision | Alternatives | Reason |
| --- | --- | --- | --- |
| 1 | One JSON schema per agent turn, with tool calls as a field in it | The API's native tool calling | vLLM can then force every reply to be valid. One code path for all agents |
| 2 | Short evidence labels such as `L3` for the model, UUIDs in the database | UUIDs in prompts, as in the spec | Small models copy short labels more reliably, and they cost fewer tokens |
| 3 | Our code copies the evidence text. The model only cites labels | The model writes the excerpt, as in the spec's schema | Invented evidence becomes impossible |
| 4 | Labels are numbered per agent and round | One shared counter | Parallel agents would get different numbers on every run, and replay would break |
| 5 | Fixed first tool calls per specialist | Let the model choose all calls | Saves one model call per agent. Every investigation needs them anyway |
| 6 | Logs and at least two specialists always run | Trust the plan | One source cannot confirm itself |
| 7 | `unknown` escalates at once, without the verifier | Verify it too | There is no claim to check |
| 8 | Two rejections, or two extra rounds, end the loop | | The spec states both limits, so whichever comes first applies |
| 9 | Accepted diagnoses lose the evidence that the verifier did not support | Keep everything cited | Fewer irrelevant citations for the reader |
| 10 | A budget reserve of 3 model calls for the final steps | One shared limit | Otherwise a long investigation could use the budget and leave no diagnosis |
| 11 | Risk, reversibility and dry-run text come from the catalogue | The model fills them in | A model must not rate its own risk |
| 12 | An `env` tool server for versions | Put it in `slurm` | The spec uses `env.versions` but lists no server for it. It applies to Kubernetes too |
| 13 | Log search takes plain words separated by a bar | Regular expressions | A bad pattern from a model could hang the server |
| 14 | No time window argument on log search | As in the spec | Log timestamps have no common format. Line ranges are used instead |
| 15 | Approvals have their own table | One approver column | Needed for the two-person rule and for the record of edits |

## Engineering

| # | Decision | Alternatives | Reason |
| --- | --- | --- | --- |
| 16 | SQLite file for tests and evaluation, Postgres in service | Postgres everywhere | The evaluation must run on an HPC node without services |
| 17 | `BEGIN IMMEDIATE` and WAL mode for SQLite | In-memory database | In-memory mode shares one transaction between tasks. See the journal, problem 1 |
| 18 | Delete queue messages when they are acknowledged | Keep the history | The stream length is then the true backlog, which the API uses to refuse work |
| 19 | One connection per tool call, with a fixed MCP protocol version | Long-lived sessions | No stale sessions to repair. The fixed version removed most of the cost |
| 20 | Feature hashing as the default embedder | A downloaded model | Same result everywhere without a download. Can be replaced by an endpoint |
| 21 | Own HTTP client for models, about 300 lines | A vendor SDK | Retries, breaker and metering are the point of the module |
| 22 | Poll pods every 15 s | A Kubernetes watch | Failed pods stay visible, so nothing is missed when the watcher restarts |
| 23 | asyncio script for the load test | Locust or k6 | The question is whether each incident finishes, not how many requests per second |
| 24 | Virtual environment outside OneDrive | `.venv` in the project | OneDrive would sync thousands of files |
| 25 | Architecture is part of PROJECT.md | A separate `architecture.md`, as in the spec | One place to keep up to date |

## Evaluation

| # | Decision | Alternatives | Reason |
| --- | --- | --- | --- |
| 26 | The mock model is a keyword classifier and is labelled as such everywhere | Canned answers per case | It exercises the real pipeline and gives an honest lower bar |
| 27 | Its rules were written before the live logs were captured, and not changed afterwards | Tune until all cases pass | Tuning on the test would make the number meaningless |
| 28 | No hints of the answer in pod names, repository names or titles | | The first version had them |
| 29 | HolmesGPT gets the same 18 tools and the same category list, and all its own tools are off | Default configuration | Its own tools would inspect the evaluation machine. One is a shell |
| 30 | HolmesGPT's time runs from its first model request to the last reply | Time of the whole command | Its start-up takes tens of seconds and is not diagnosis |
| 31 | Both systems are metered by the same code | Each tool's own numbers | Otherwise the token and energy figures are not comparable |
| 32 | GPUAlert modes outside our categories count as correct only when we answer `unknown` | Drop those logs | Knowing when not to answer is part of the job |

## After the first run with a real model

| # | Decision | Alternatives | Reason |
| --- | --- | --- | --- |
| 33 | The answer form is explained in the prompt, and every field is required | Rely on the JSON schema, as before | vLLM enforces a schema and does not show it to the model. Specialists left `findings` empty in 13 of 20 log analyses |
| 34 | A specialist that reports nothing is asked once more | Take silence as "finished" | Its notes often held the answer |
| 35 | The verifier checks every cited line and gives a reason before it decides | Decision with a free reason | It had never given a reason. Now its refusals can be read and judged |
| 36 | A doubted diagnosis is accepted if a second round gives the same answer and nothing speaks against it | Accept at once, or always escalate | Accepting at once let wrong answers through. Always escalating sent correct ones to a person |
| 37 | Failures were studied in 16 cases, and the other 15 were kept to test the change (`bench/splits.yaml`) | Study all cases | A change that is fitted to the test proves nothing |
| 38 | Version 2 is tested on a second sample of GPUAlert logs | The first sample again | The results of the first sample, by type of failure, had been read |
| 39 | HolmesGPT gets the model's real limits, the incident in our agents' words, and repeated requests after a lost connection | Its defaults | Each of these had cost it points through our setup |
| 40 | Energy is read only from the GPUs of the job, and each model server names its own | Sum over the node | A shared node would add other people's work |
| 41 | The container image is built in a CPU job | On the login node | Login nodes allow 3 GB of memory per user |
| 42 | Version 1 stays available: prompts `*.v1.md` and the git tag `pipeline-v1` | Replace it | Its results can be reproduced |
| 43 | Each category says what does not belong to it (prompts version 3) | A blind reader, no second look, older prompts | Tested one at a time. It lowered wrong answers most without losing known causes |
| 44 | The blind reader is a switch, off by default | On | It let the fewest wrong answers through, and blocked real GPU memory errors |
| 45 | The line that names the injected failure is removed from outside logs | Keep the logs as published | It gives the answer away |
| 46 | All three versions were measured again on a third sample of outside logs | Compare with earlier numbers | Only equal logs, without that line, give a fair comparison |
| 47 | The fixed evidence rules run again after the verifier has dropped lines | Only before the model is asked | A diagnosis could end with only a runbook as evidence |
| 48 | The results of version 3 stay as measured, with the effect of fix 47 given as a range | Run again after the fix | The third sample is no longer unseen, and the fix changes at most 3 of its 150 answers |
| 49 | Harder cases live in their own folder | Add them to the 31 | Earlier results stay comparable, and the new set can be reported alone |
| 50 | Each Slurm job picks free ports, and refuses a port that already answers | Fixed ports | On a shared node another user's server answered on ours |
| 51 | The demo GIF uses the stand-in keyword model, and says so on every frame | Record the real model | It runs on a laptop without a GPU; real-model numbers are in the tables |
| 52 | An answer of `unknown` counts as escalated for every system | Use the status only | HolmesGPT has no escalation step, and its `unknown` was counted as a confident wrong answer |
| 53 | Costs use $1.55 per GPU hour, the median on-demand price of an L40S in December 2026 | $1, a round number | The owner chose a market price. NYU HPC does not bill per hour |
| 54 | The GPU price is not part of the config hash | Keep it in | It changes cost and nothing else, like a server address. All hashes changed once on 21 December 2026: `vllm.yaml` went from `b455c7` to `7874dd`. Run IDs before that carry the old hashes |
| 55 | MIT licence, chosen by the owner on 27 December 2026 | Apache 2.0, or none | Short and widely known. Without a licence nobody else may use the published release |
