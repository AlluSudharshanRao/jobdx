#!/usr/bin/env bash
#SBATCH --job-name=clustermedic-eval
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=%x-%j.out
# Everything that needs a real model, on one GPU node: no tunnel, and energy is read on the same node.
# Needs prepare.sh and image.sbatch first. Submit from the repository root, after committing, so that the
# reports carry a clean git SHA:
#   sbatch --account=<account> --partition=<GPU partition> deploy/slurm/eval.sbatch
# scripts/rehearse_slurm.sh runs this file without a cluster.
# STAGES picks what to run: main ablations sweep holmes external prefix routed. Routed serves a second
# model and needs a second GPU: add --gres=gpu:2. ABLATIONS names the configurations of that stage.
# OUTSIDE_CONFIGS and OUTSIDE_SAMPLES do the same for the outside logs. HARD=1 uses bench/cases_hard instead of
# bench/cases in the main, ablations and holmes stages.
set -uo pipefail
cd "${SLURM_SUBMIT_DIR:-.}"
source deploy/slurm/common.sh
STAGES=${STAGES:-"main ablations sweep holmes external prefix"}
REPEATS=${REPEATS:-3}
CASES=${CASES:-all}
REPORTS=${REPORTS:-reports}
CM="$UV_PROJECT_ENVIRONMENT/bin/clustermedic"
export LOG_LEVEL=WARNING
mkdir -p "$CM_WORK/logs" "$REPORTS"
trap 'kill $(jobs -p) 2>/dev/null' EXIT
failed=()
run() { echo "=== $*"; "$@" || failed+=("$*"); }
evaluate() { run "$CM" eval ${HARD:+--hard} --cases "$CASES" --out "$REPORTS" --eval-config "configs/eval/$1.yaml" "${@:2}"; }
wants() { [[ " $STAGES " == *" $1 "* ]]; }

# Ports chosen free on this node: other users' servers may run on the usual ones.
free_port() { "$UV_PROJECT_ENVIRONMENT/bin/python" -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'; }
export CM_VLLM_PORT=$(free_port) CM_SMALL_VLLM_PORT=$(free_port) CM_NODE_AGENT_PORT=$(free_port)
GPUS=${CUDA_VISIBLE_DEVICES:-0}
nvidia-smi -i "$GPUS" --query-gpu=name,driver_version,memory.total,power.limit --format=csv | tee "$REPORTS/gpu-$SLURM_JOB_ID.csv"
nvidia-smi -i "$GPUS" --query-gpu=timestamp,index,utilization.gpu,power.draw,memory.used --format=csv,nounits -l 5 \
  >"$REPORTS/gpu-$SLURM_JOB_ID-samples.csv" &
"$CM" node-agent --port "$CM_NODE_AGENT_PORT" >"$CM_WORK/logs/node-agent-$SLURM_JOB_ID.log" 2>&1 &  # sees every GPU of this job
export CUDA_VISIBLE_DEVICES=${GPUS%%,*}  # the large model gets the first one

start_vllm "$MODEL" "$REVISION" "$CM_VLLM_PORT" 0.90 --enable-prefix-caching || exit 1
echo "energy counter: $(curl -sf "http://127.0.0.1:$CM_NODE_AGENT_PORT/energy_total" || echo "MISSING, so energy will be reported as not measured")"
wants main && evaluate vllm --repeats "$REPEATS"
if wants ablations; then
  for name in ${ABLATIONS:-vllm-no-verifier vllm-no-knowledge vllm-single-agent}; do
    evaluate "$name" --repeats "$REPEATS"
  done
fi
wants sweep && for n in 1 2 4 8 16; do evaluate vllm --repeats 1 --concurrency $n; done
wants holmes && run "$UV_PROJECT_ENVIRONMENT/bin/python" -m bench.harness.holmes --holmes "$CM_WORK/holmes/bin/holmes" \
  --version "$HOLMES_VERSION" ${HARD:+--hard} --eval-config configs/eval/vllm.yaml --repeats "$REPEATS" --cases "$CASES" --out "$REPORTS"
outside() { run "$UV_PROJECT_ENVIRONMENT/bin/python" -m bench.harness.external "$CM_WORK/gpualert-eval" \
  --eval-config "configs/eval/$1.yaml" --sample "$2" --transcripts "$CM_WORK/transcripts/$SLURM_JOB_ID-$1-$2.jsonl" --out "$REPORTS"; }
wants external && for name in ${OUTSIDE_CONFIGS:-vllm}; do for n in ${OUTSIDE_SAMPLES:-1}; do outside "$name" "$n"; done; done
if wants routed; then
  large=$VLLM_PID
  if [ "$GPUS" = "${GPUS#*,}" ]; then failed+=("routed: this job has only one GPU")
  elif CUDA_VISIBLE_DEVICES=$(cut -d, -f2 <<<"$GPUS") start_vllm "$SMALL_MODEL" "$SMALL_REVISION" "$CM_SMALL_VLLM_PORT" 0.90 --enable-prefix-caching
  then evaluate vllm-routed --repeats "$REPEATS"; fi
  VLLM_PID=$large
fi
if wants prefix; then
  kill "$VLLM_PID"; wait "$VLLM_PID" 2>/dev/null
  start_vllm "$MODEL" "$REVISION" "$CM_VLLM_PORT" 0.90 --no-enable-prefix-caching &&
    evaluate vllm-no-prefix-cache --repeats 1
fi
echo "reports:"; ls -t "$REPORTS"/*.md | head -20
[ ${#failed[@]} -eq 0 ] || { printf 'FAILED: %s\n' "${failed[@]}"; exit 1; }
