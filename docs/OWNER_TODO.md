# Tasks for the owner

Things that need your account, your hardware or your decision.

## 1. Run the real evaluation on NYU HPC

This fills every [TBD] in the documentation. The login node answered from this machine on 19 December 2026,
but it needs your interactive login, so nothing has run there yet.

```bash
ssh torch                                   # your existing SSH host entry
cd $SCRATCH && git clone <your repository> clustermedic-repo && cd clustermedic-repo
sacctmgr -nP show assoc user=$USER format=account,partition     # find your account
sinfo -o "%P %G %D"                                             # find a GPU partition
bash deploy/slurm/prepare.sh                                    # about 70 GB in $SCRATCH
sbatch --account=<account> --partition=<partition> deploy/slurm/eval.sbatch
```

The GitHub repository is private, so cloning it on the cluster needs your GitHub login there. To avoid that,
copy it instead, from this folder:
`git bundle create cm.bundle main`, then `scp cm.bundle dtn.torch.hpc.nyu.edu:`, then on the cluster
`git clone cm.bundle clustermedic-repo`.

- The default model, Qwen2.5-14B-Instruct, needs a GPU with about 40 GB or more. On a 24 GB card run
  `MODEL=Qwen/Qwen2.5-7B-Instruct REVISION=a09a35458c702b33eeacc393d103063234e8bc28` before both commands,
  and put the same model in `configs/eval/vllm.yaml`.
- The job asks for 4 hours. `STAGES="main" sbatch ...` runs only the main evaluation.
- The scripts assume that compute nodes cannot download, and that Apptainer or Singularity is available.
  Neither was checked on the cluster.
- Copy `reports/*` back and commit them. Then fill the tables with `clustermedic compare`.

## 2. Set the GPU price

`gpu_hourly_usd: 1.00` in `configs/eval/vllm.yaml` is an assumption. Use your real figure before quoting cost.

## 3. Human checks that the spec asks for

- Read the HolmesGPT answers where its category was mapped by the rubric and not named (`note` in the report).
- Label 20 diagnosis summaries if you want a model to judge summary quality. That judge is not built.

## 4. Before publishing

- **The name is taken.** At least two GitHub repositories are already called `clustermedic`. The name is free
  on PyPI.
- Push to GitHub so that CI runs for the first time.
- Docker's saved login for `ghcr.io` on this laptop is refused. `docker logout ghcr.io` or a new login fixes it.
- The blog post, LinkedIn post and demo video (milestone 4) should wait for real results.

## 5. Real cluster access

- Slurm: set `CLUSTERMEDIC_SLURM_PREFIX`, for example to `ssh login-node`, with a read-only account.
- Decide whether approved actions should ever run for real. Today they are only recorded.
