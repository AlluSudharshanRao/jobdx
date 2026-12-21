# Shared settings. Sourced by the scripts in this folder. Override any of them in the environment.
# The folder keeps the project's old name: the models, image and environment in it were set up before the rename.
export CM_WORK=${CM_WORK:-${SCRATCH:?set SCRATCH or CM_WORK}/clustermedic}
export VLLM_IMAGE=${VLLM_IMAGE:-docker://vllm/vllm-openai:v0.35.0}
export VLLM_SIF=${VLLM_SIF:-$CM_WORK/vllm-v0.35.0.sif}
export MODEL=${MODEL:-Qwen/Qwen2.5-14B-Instruct}
export REVISION=${REVISION:-cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8}
export SMALL_MODEL=${SMALL_MODEL:-Qwen/Qwen2.5-7B-Instruct}
export SMALL_REVISION=${SMALL_REVISION:-a09a35458c702b33eeacc393d103063234e8bc28}
export MAX_MODEL_LEN=${MAX_MODEL_LEN:-32768}
export MAX_NUM_SEQS=${MAX_NUM_SEQS:-16}
export HOLMES_VERSION=0.50.0
# These two ignore the environment: torch sets its own values in every shell, also inside a job.
export HF_HOME=$CM_WORK/hf
export APPTAINER_CACHEDIR=$CM_WORK/apptainer-cache
export UV_CACHE_DIR=${UV_CACHE_DIR:-$CM_WORK/uv-cache}
export UV_PROJECT_ENVIRONMENT=$CM_WORK/venv
export UV_PYTHON_INSTALL_DIR=${UV_PYTHON_INSTALL_DIR:-$CM_WORK/python}
# Not the login node's own Python: compute nodes may not have it.
export UV_PYTHON_PREFERENCE=only-managed
export PATH=$CM_WORK/tools/bin:$HOME/.local/bin:$PATH
CONTAINER=$(command -v apptainer || command -v singularity || true)

start_vllm() { # model revision port memory_fraction [extra flags...]
  local model=$1 revision=$2 port=$3 fraction=$4; shift 4
  # On a shared node another user's server may already answer here, and every request would go to it.
  if curl -s -o /dev/null "http://127.0.0.1:$port/"; then echo "port $port is already in use on $(hostname)"; return 1; fi
  # A clean environment: packages, variables and mounts of the user must not reach the container.
  mkdir -p "$CM_WORK/home"
  env -u APPTAINER_BINDPATH -u SINGULARITY_BINDPATH \
    "$CONTAINER" exec --nv --cleanenv --home "$CM_WORK/home" --bind "$CM_WORK" --env HF_HOME="$HF_HOME" \
    --env HF_HUB_OFFLINE=1 --env VLLM_NO_USAGE_STATS=1 --env CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}" "$VLLM_SIF" \
    vllm serve "$model" --revision "$revision" --host 127.0.0.1 --port "$port" \
    --max-model-len "$MAX_MODEL_LEN" --max-num-seqs "$MAX_NUM_SEQS" --gpu-memory-utilization "$fraction" \
    --enable-auto-tool-choice --tool-call-parser hermes --enable-prompt-tokens-details "$@" \
    >"$CM_WORK/logs/vllm-$port-${SLURM_JOB_ID:-local}.log" 2>&1 &
  VLLM_PID=$!
  echo "waiting for $model on port $port (pid $VLLM_PID)"
  for _ in $(seq 1 360); do
    curl -sf "http://127.0.0.1:$port/health" >/dev/null && kill -0 "$VLLM_PID" 2>/dev/null && return 0
    kill -0 "$VLLM_PID" 2>/dev/null || { echo "vLLM exited early:"; tail -40 "$CM_WORK/logs/vllm-$port-${SLURM_JOB_ID:-local}.log"; return 1; }
    sleep 5
  done
  echo "vLLM did not become ready in 30 minutes"; return 1
}
