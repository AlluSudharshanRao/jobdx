#!/usr/bin/env bash
# Run once on a login or data-transfer node: downloads the container, models and Python packages.
# Needs about 70 GB free in $SCRATCH.
set -euo pipefail
cd "$(dirname "$0")/../.."
source deploy/slurm/common.sh
mkdir -p "$CM_WORK/logs"
[ -n "$CONTAINER" ] || { echo "neither apptainer nor singularity is on PATH; try: module avail apptainer"; exit 1; }
# uv goes into $CM_WORK too, so that nothing is written to the small home quota.
command -v uv >/dev/null || { python3 -m venv "$CM_WORK/tools" && "$CM_WORK/tools/bin/pip" install -q uv; }
uv sync --python 3.12 --extra gpu

# The downloads do not depend on each other. Each one has its own log, and a failed one can be repeated.
pull_image() { [ -f "$VLLM_SIF" ] || { "$CONTAINER" pull "$VLLM_SIF.part" "$VLLM_IMAGE" && mv "$VLLM_SIF.part" "$VLLM_SIF"; }; }
pull_model() { uvx --from huggingface_hub hf download "$1" --revision "$2"; }
pull_holmes() {
  [ -x "$CM_WORK/holmes/bin/holmes" ] && return
  uv venv --clear --python 3.12 "$CM_WORK/holmes" && uv pip install --python "$CM_WORK/holmes/bin/python" "holmesgpt==$HOLMES_VERSION"
}
declare -A pids
pull_image >"$CM_WORK/logs/prepare-image.log" 2>&1 & pids[image]=$!
pull_holmes >"$CM_WORK/logs/prepare-holmes.log" 2>&1 & pids[holmes]=$!
{ pull_model "$MODEL" "$REVISION" && pull_model "$SMALL_MODEL" "$SMALL_REVISION"; } >"$CM_WORK/logs/prepare-models.log" 2>&1 & pids[models]=$!
failed=0
for name in "${!pids[@]}"; do
  if wait "${pids[$name]}"; then echo "$name: ready"; else echo "$name: FAILED, see $CM_WORK/logs/prepare-$name.log"; failed=1; fi
done
[ "$failed" -eq 0 ] || exit 1
echo "ready. Next: sbatch --account=<account> --partition=<partition> deploy/slurm/eval.sbatch"
