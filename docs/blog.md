# I built a team of AI agents to debug GPU jobs. The most useful result was where it fails.

*Draft, 20 December 2026. Not published.*

A training job dies at night. The last error says "NCCL timeout", so you look at the network. Hours later you find that
one GPU had a memory fault, and the other GPUs were only waiting for it.

ClusterMedic does that search. Four specialist agents read logs, metrics, configuration and runbooks. A supervisor names a
cause and cites the lines that show it. A verifier reads those lines again and looks for faults. Then a person approves the
fix, or not. It runs on an open model, Qwen2.5-14B, on one L40S GPU.

## The numbers

31 recorded failures, three runs each, the same model and tools for everyone:

| | ClusterMedic, team | One agent | HolmesGPT 0.50.0 |
| --- | --- | --- | --- |
| Right cause | 89.2% | 76.3% | 74.2% |
| Wrong, and not flagged as doubtful | 1.1% | 12.9% | 20.4% |
| Median time | 55.9 s | 22.9 s | 9.6 s |
| GPU cost, at $1.55 per hour | $0.0082 | $0.0048 | $0.0054 |

That table looks like a success. This one is why I would not let it work alone yet. 150 logs from another project, which no
version had seen:

| | Right | Wrong, and not flagged |
| --- | --- | --- |
| ClusterMedic, team | 83.3% | 12.7% |
| Without the verifier | 76.0% | 24.0% |
| Always saying "I don't know" | 73.3% | 0% |
| A list of keywords | 100% | 0% |

Most of those failures are not in our list of causes, so "I don't know" is often right. And a list of keywords wins, because
those logs name their own failure.

## Four things that went wrong

**The model knew the answer, and we threw it away.** Version 1 got 62.4%, less than a single agent. We forced the model to
fill in a form, and never told it what the fields meant. 13 of 20 log analyses ended
without a finding, although the private notes often held the answer. Explaining the form was the main step to 87.1%.

**The repair made it overconfident.** Version 2 passed on far more wrong answers on foreign logs. I suspected the new verifier
rule and the new prompts. Switching each back, one at a time, showed that neither was to blame. Lost findings had made
version 1 say "I don't know", which was often right by accident. What helped was one sentence per category about what does
*not* belong to it.

**The baseline was bad because of us.** HolmesGPT first scored 0%, then 20%. Both times the fault was in our setup. If a
baseline looks terrible, check your own work first.

**A safety rule had a hole.** "A runbook alone is not proof" was checked before the verifier removed weak evidence, and not
after. Eight wrong answers got through. No average showed it. I found it by reading one answer.

## What I would tell you to copy

- Let models cite evidence by label, and look the text up in code. They cannot invent a line.
- Test on data that you did not write. Our own cases called version 2 a success.
- Report two numbers: how often it is right, and how often it is wrong without saying so.
- Change one thing at a time.

## Limits

31 cases are few, and I wrote 26 of them. The lead over HolmesGPT is 15.1 points, with an interval from 1.1 to 30.1. The
outside logs were new, but their types of failure were known when I wrote the last version. One model and one type of GPU
were tested, and nothing has run on a live cluster yet.

All reports, with run IDs, are in the repository. [How it was built](BUILD_JOURNAL.md) has every problem, cause and solution.
