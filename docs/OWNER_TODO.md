# Tasks for the owner

Things that need your account, your hardware or your decision.

## 1. Repeat the evaluation on NYU HPC

Versions 1, 2 and 3 were evaluated there on 19 and 20 December 2026. Everything is in
`$SCRATCH/clustermedic`. You only need this section to run it again. To start from nothing:

```bash
ssh torch                                   # your existing SSH host entry
mkdir $SCRATCH/clustermedic && cd $SCRATCH/clustermedic && git clone <your repository> repo && cd repo
sacctmgr -nP show assoc user=$USER format=account,partition     # find your account
sinfo -o "%P %G %D"                                             # find a GPU partition
bash deploy/slurm/prepare.sh                                    # models and packages
image=$(sbatch --parsable --account=<account> --partition=<CPU partition> deploy/slurm/image.sbatch)
sbatch --dependency=afterok:$image --kill-on-invalid-dep=yes \
  --account=<account> --partition=<GPU partition> deploy/slurm/eval.sbatch
```

The GitHub repository is public, so the cluster can clone it without a login. To run commits that are not pushed,
copy it instead, from this folder:
`git bundle create cm.bundle main`, then `scp cm.bundle dtn.torch.hpc.nyu.edu:`, then on the cluster
`git clone cm.bundle repo`.

- The default model, Qwen2.5-14B-Instruct, needs a GPU with about 40 GB or more. On a 24 GB card run
  `MODEL=Qwen/Qwen2.5-7B-Instruct REVISION=a09a35458c702b33eeacc393d103063234e8bc28` before both commands,
  and put the same model in `configs/eval/vllm.yaml`.
- The job asks for 4 hours. `STAGES="main" sbatch ...` runs only the main evaluation.
- Do not build the container image on a login node. Each user has 3 GB of memory there, files in `/tmp` count as
  memory, and the build is killed.
- `image.sbatch` built the image in 4 minutes from layers that were already in the cache. Whether CPU nodes can
  download it was not checked. With the layers in the cache, `VLLM_IMAGE=oci:$SCRATCH/clustermedic/apptainer-cache/cache/blob` before `sbatch` avoids it.
- `sbatch --test-only` with the same options prints an estimated start and submits nothing. Waiting times differ
  by days between partitions.
- Copy `reports/*` back and commit them. Then fill the tables with `jobdx compare`.

## 2. The GPU price

`gpu_hourly_usd: 1.55` in `configs/eval/vllm.yaml`: the median on-demand price of an NVIDIA L40S in December 2026, the owner's choice on 21 December 2026.
Prices change. Change it there if you quote cost for other hardware or a later date.

## 3. Experiments that need a decision

- **A hosted model against the self-served one.** The spec asks for it. It needs an API key and costs money.

## 4. Human checks that the spec asks for

- Read the HolmesGPT answers where its category was mapped by the rubric and not named (`note` in the report).
- Label 20 diagnosis summaries if you want a model to judge summary quality. That judge is not built.

## 5. Before publishing

- **The name.** The project was called ClusterMedic until 21 December 2026. That name was taken on GitHub, so the owner
  chose JobDx ("Dx" for diagnosis). No repository or PyPI package of that name was found then. Trademarks were not
  checked.
- **Make the container image public.** The repository is public, but the package `jobdx` is not, so nobody else can
  install release 0.3.0: GitHub, your profile, Packages, `jobdx`, Package settings, Change visibility.
- **Choose a licence.** The public repository has none, so others have no permission to use the code.
- Docker's saved login for `ghcr.io` on this laptop is refused. `docker logout ghcr.io` or a new login fixes it.
- Read and change the drafts of the [blog post](blog.md) and the [LinkedIn post](linkedin.md). They are written in your
  name. Keep the result on outside logs next to the 89.2%.
- A [demo GIF](img/demo.gif) and an [architecture image](img/architecture.svg) are made. The GIF uses the stand-in
  keyword model on recorded cases, and says so. A video with the real model is not made.

## 6. Real cluster access

- Slurm: set `JOBDX_SLURM_PREFIX`, for example to `ssh login-node`, with a read-only account.
- Decide whether approved actions should ever run for real. Today they are only recorded.
