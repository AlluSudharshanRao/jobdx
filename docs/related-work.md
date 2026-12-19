# Related work

ClusterMedic is not a new kind of product. It is specific to GPU and ML jobs, benchmarked, and measured on cost
and energy.

| System | What it does | How ClusterMedic differs |
| --- | --- | --- |
| [HolmesGPT](https://www.cncf.io/blog/2026/01/07/holmesgpt-agentic-troubleshooting-built-for-the-cloud-native-era/) (CNCF) | Agent that troubleshoots Kubernetes and cloud systems from telemetry and runbooks | Our external baseline. We target GPU and ML failures and add a labelled benchmark, a verifier and energy metering |
| [K8sGPT](https://computingforgeeks.com/k8sgpt-vs-holmesgpt/) (CNCF) | Fixed analysers over a cluster, explained by a model | We investigate across logs, metrics and configuration |
| Commercial agents, such as Azure SRE Agent and Elastic | Incident investigation for production web services | Closed and general. Ours is open, GPU-specific and measured |
| [TSGuard](https://arxiv.org/abs/2506.01481) (called AidAI in the build spec) | Multi-agent diagnosis of AI workload incidents in the cloud, for the user and not the provider | Motivates multi-step investigation. Ours is an open, reproducible take on the problem |
| [GPUAlert](https://arxiv.org/abs/2607.01409) | Wraps a training command, classifies why it failed and sends a notice. Publishes labelled logs | Similar categories. We add investigation beyond the log, fixes and serving problems. We use its logs as an independent test |
| [AMD MaxText-Slurm diagnosis](https://rocm.blogs.amd.com/software-tools-optimization/maxtext-slurm-agentic-diagnosis/README.html) | Agent that reads logs, Prometheus and code for Slurm training, without control of jobs | Same read-only principle. We add inference, a benchmark and approved actions |
| [Agents for NCCL watchdog timeouts](https://atscaleconference.com/leveraging-agents-to-debug-nccl-watchdog-timeouts/) (@Scale) | Compares evidence across ranks to debug NCCL timeouts | Informs our NCCL cases and the rule to look for the rank that failed first |

The descriptions follow the build spec and the papers' abstracts. No performance claims are copied from them.
