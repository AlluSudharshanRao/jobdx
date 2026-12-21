# LinkedIn draft

*Not published. Check the project name and make the repository public first.*

I built ClusterMedic: a team of AI agents that finds out why a GPU training job failed, shows the log lines that prove it,
and proposes a fix that a person approves. It runs on an open 14B model on one GPU.

On 31 recorded failures it found the cause in 89% of the runs. A single agent got 76%, and HolmesGPT, an existing open-source
agent, got 74% with the same model and tools. It takes about a minute and less than one cent of GPU time per incident, at market rates.

The more useful number is another one. On 150 logs from a project I had nothing to do with, 12.7% of its answers were wrong
without any warning. So a person still checks every diagnosis.

What I learned:
- My first version did worse than a single agent. The model had the answer and we lost it on the way.
- Fixing that made it overconfident. Only foreign data showed it.
- Reading one answer found a hole in a safety rule that no average had shown.

[link]
