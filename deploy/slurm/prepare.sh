#!/usr/bin/env bash
# Run once on a login or data-transfer node: downloads the models and Python packages. The container image is
# built by image.sbatch, because unpacking it needs more memory than a login node allows.
# Needs about 70 GB free in $SCRATCH, with the image.
set -euo pipefail
cd "$(dirname "$0")/../.."
source deploy/slurm/common.sh
mkdir -p "$CM_WORK/logs"
[ -n "$CONTAINER" ] || { echo "neither apptainer nor singularity is on PATH; try: module avail apptainer"; exit 1; }
# uv goes into $CM_WORK too, so that nothing is written to the small home quota.
command -v uv >/dev/null || { python3 -m venv "$CM_WORK/tools" && "$CM_WORK/tools/bin/pip" install -q uv; }
uv sync --python 3.12 --extra gpu

# The downloads do not depend on each other. Each one has its own log, and a failed one can be repeated.
pull_model() { uvx --from huggingface_hub hf download "$1" --revision "$2"; }
pull_holmes() {
  [ -x "$CM_WORK/holmes/bin/holmes" ] && return
  uv venv --clear --python 3.12 "$CM_WORK/holmes" && uv pip install --python "$CM_WORK/holmes/bin/python" "holmesgpt==$HOLMES_VERSION"
}
pull_corpus() { # see bench/THIRD_PARTY.md
  local folder=$CM_WORK/gpualert-eval
  [ -d "$folder" ] || git clone -q https://github.com/Parv-01/gpualert-eval "$folder"
  git -C "$folder" checkout -q f402b79fec11832bfb30aa02a8ca5fc6b4548a41
}
declare -A pids
pull_holmes >"$CM_WORK/logs/prepare-holmes.log" 2>&1 & pids[holmes]=$!
pull_corpus >"$CM_WORK/logs/prepare-corpus.log" 2>&1 & pids[corpus]=$!
{ pull_model "$MODEL" "$REVISION" && pull_model "$SMALL_MODEL" "$SMALL_REVISION"; } >"$CM_WORK/logs/prepare-models.log" 2>&1 & pids[models]=$!
failed=0
for name in "${!pids[@]}"; do
  if wait "${pids[$name]}"; then echo "$name: ready"; else echo "$name: FAILED, see $CM_WORK/logs/prepare-$name.log"; failed=1; fi
done
[ "$failed" -eq 0 ] || exit 1
echo "ready. Next: image.sbatch, then eval.sbatch. See docs/OWNER_TODO.md"
