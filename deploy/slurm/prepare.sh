#!/usr/bin/env bash
# Run once on a login or data-transfer node: downloads the container, models and Python packages.
# Needs about 70 GB free in $SCRATCH.
set -euo pipefail
cd "$(dirname "$0")/../.."
source deploy/slurm/common.sh
mkdir -p "$CM_WORK/logs"
[ -n "$CONTAINER" ] || { echo "neither apptainer nor singularity is on PATH; try: module avail apptainer"; exit 1; }
command -v uv >/dev/null || python3 -m pip install --user uv
uv sync --python 3.12 --extra gpu
[ -f "$VLLM_SIF" ] || "$CONTAINER" pull "$VLLM_SIF" "$VLLM_IMAGE"
uvx --from huggingface_hub hf download "$MODEL" --revision "$REVISION" >/dev/null
uvx --from huggingface_hub hf download "$SMALL_MODEL" --revision "$SMALL_REVISION" >/dev/null
[ -x "$CM_WORK/holmes/bin/holmes" ] || { uv venv --python 3.12 "$CM_WORK/holmes"; uv pip install --python "$CM_WORK/holmes/bin/python" "holmesgpt==$HOLMES_VERSION"; }
echo "ready. Next: sbatch --account=<account> --partition=<partition> deploy/slurm/eval.sbatch"
