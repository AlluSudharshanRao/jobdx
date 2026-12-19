#!/usr/bin/env bash
#SBATCH --job-name=clustermedic-vllm
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=%x-%j.out
# Only the model server and the node agent, for use from another machine through an SSH tunnel:
#   ssh -N -L 8000:127.0.0.1:8000 -L 9410:127.0.0.1:9410 -J torch <user>@<node printed below>
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-.}"
source deploy/slurm/common.sh
mkdir -p "$CM_WORK/logs"
trap 'kill $(jobs -p) 2>/dev/null' EXIT
"$UV_PROJECT_ENVIRONMENT/bin/clustermedic" node-agent >"$CM_WORK/logs/node-agent-$SLURM_JOB_ID.log" 2>&1 &
start_vllm "$MODEL" "$REVISION" 8000 0.90 --enable-prefix-caching
echo "ready on $(hostname)"
wait
