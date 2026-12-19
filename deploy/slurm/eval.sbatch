#!/usr/bin/env bash
#SBATCH --job-name=clustermedic-eval
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=%x-%j.out
# Everything that needs a real model, on one GPU node: no tunnel, and energy is read on the same node.
# Run deploy/slurm/prepare.sh first. Submit from the repository root, after committing, so that the
# reports carry a clean git SHA:
#   sbatch --account=<account> --partition=<partition> deploy/slurm/eval.sbatch
# STAGES picks what to run: main ablations sweep prefix holmes routed (routed needs about 48 GB of GPU memory).
set -uo pipefail
cd "${SLURM_SUBMIT_DIR:-.}"
source deploy/slurm/common.sh
STAGES=${STAGES:-"main ablations sweep prefix holmes"}
REPEATS=${REPEATS:-3}
CM="$UV_PROJECT_ENVIRONMENT/bin/clustermedic"
export LOG_LEVEL=WARNING
mkdir -p "$CM_WORK/logs" reports
trap 'kill $(jobs -p) 2>/dev/null' EXIT
failed=()
run() { echo "=== $*"; "$@" || failed+=("$*"); }
wants() { [[ " $STAGES " == *" $1 "* ]]; }

nvidia-smi --query-gpu=name,driver_version,memory.total,power.limit --format=csv | tee "reports/gpu-$SLURM_JOB_ID.csv"
"$CM" node-agent >"$CM_WORK/logs/node-agent-$SLURM_JOB_ID.log" 2>&1 &
sleep 3
curl -sf http://127.0.0.1:9410/energy_total || echo "WARNING: no energy counter on this GPU; energy will be reported as not measured"

start_vllm "$MODEL" "$REVISION" 8000 0.90 --enable-prefix-caching || exit 1
E='configs/eval'
wants main && run "$CM" eval --eval-config $E/vllm.yaml --repeats "$REPEATS"
if wants ablations; then
  for name in vllm-no-verifier vllm-no-knowledge vllm-single-agent; do
    run "$CM" eval --eval-config $E/$name.yaml --repeats "$REPEATS"
  done
fi
wants sweep && for n in 1 2 4 8 16; do run "$CM" eval --eval-config $E/vllm.yaml --repeats 1 --concurrency $n; done
wants holmes && run "$UV_PROJECT_ENVIRONMENT/bin/python" -m bench.harness.holmes --holmes "$CM_WORK/holmes/bin/holmes" \
  --version "$HOLMES_VERSION" --eval-config $E/vllm.yaml --repeats "$REPEATS"
if wants prefix; then
  kill "$VLLM_PID"; wait "$VLLM_PID" 2>/dev/null
  start_vllm "$MODEL" "$REVISION" 8000 0.90 --no-enable-prefix-caching &&
    run "$CM" eval --eval-config $E/vllm-no-prefix-cache.yaml --repeats 1
fi
if wants routed; then
  kill "$VLLM_PID"; wait "$VLLM_PID" 2>/dev/null
  start_vllm "$MODEL" "$REVISION" 8000 0.62 --enable-prefix-caching &&
    start_vllm "$SMALL_MODEL" "$SMALL_REVISION" 8001 0.33 --enable-prefix-caching &&
    run "$CM" eval --eval-config $E/vllm-routed.yaml --repeats "$REPEATS"
fi
echo "reports:"; ls -t reports/*.md | head -20
[ ${#failed[@]} -eq 0 ] || { printf 'FAILED: %s\n' "${failed[@]}"; exit 1; }
