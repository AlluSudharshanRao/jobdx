#!/usr/bin/env bash
#SBATCH --job-name=clustermedic-image
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=%x-%j.out
# Builds the vLLM container image in a CPU job. On the login nodes of torch each user has 3 GB of memory, files
# in /tmp count as memory, and the unpacked image is much larger, so a build there is killed.
#   sbatch --account=<account> --partition=<CPU partition> deploy/slurm/image.sbatch
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-.}"
source deploy/slurm/common.sh
[ ! -f "$VLLM_SIF" ] || { echo "already built: $VLLM_SIF"; exit 0; }
APPTAINER_TMPDIR=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/clustermedic-image.XXXXXX")
export APPTAINER_TMPDIR
trap 'chmod -R u+rwX "$APPTAINER_TMPDIR"; rm -rf "$APPTAINER_TMPDIR"' EXIT
df -hT "$APPTAINER_TMPDIR"
# mksquashfs sizes itself from the whole node, not from this job, so it gets explicit limits.
"$CONTAINER" build --force --mksquashfs-args "-processors ${SLURM_CPUS_PER_TASK:-4} -mem 8G" "$VLLM_SIF.part" "$VLLM_IMAGE"
"$CONTAINER" exec --cleanenv --no-home "$VLLM_SIF.part" \
  python3 -c 'from importlib.metadata import version; print("vllm", version("vllm"), "torch", version("torch"))'
# Starting the server needs a GPU. This only checks that this version knows the options in common.sh.
options=$("$CONTAINER" exec --cleanenv --no-home "$VLLM_SIF.part" vllm serve --help=all 2>&1 || true)
for flag in $(sed -n '/vllm serve/,/logs/p' deploy/slurm/common.sh | grep -oE -- '--[a-z][a-z-]+' | sort -u) --enable-prefix-caching; do
  grep -q -- "$flag" <<<"$options" || echo "WARNING: vllm serve does not list $flag"
done
mv "$VLLM_SIF.part" "$VLLM_SIF"
ls -lh "$VLLM_SIF"
