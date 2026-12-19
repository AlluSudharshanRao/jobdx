#!/usr/bin/env bash
# Reproduce five real failures in throwaway containers and capture their output.
# Usage: bench/live/capture.sh <output folder>     Needs Docker, and network for the first run.
set -u
OUT=${1:?output folder}; mkdir -p "$OUT"
HERE=$(cd "$(dirname "$0")" && { pwd -W 2>/dev/null || pwd; })  # pwd -W: Windows path for Git Bash
IMG=python:3.12-slim-bookworm
export MSYS_NO_PATHCONV=1
docker volume create clustermedic-live >/dev/null
docker run --rm -v clustermedic-live:/deps $IMG sh -c '
  [ -d /deps/torch ] || { pip install -q --root-user-action=ignore --target /deps/torch --index-url https://download.pytorch.org/whl/cpu \
    --extra-index-url https://pypi.org/simple torch==2.2.2 "numpy<2" requests; }
  [ -d /deps/abi ] || pip install -q --root-user-action=ignore --target /deps/abi --no-deps pandas==2.1.1 numpy==2.0.2 python-dateutil pytz tzdata six'
job() { # name, deps, docker options..., -- mode
  local name=$1 deps=$2; shift 2; local opts=(); while [ "$1" != -- ]; do opts+=("$1"); shift; done; shift
  docker run --rm -v clustermedic-live:/deps:ro -v "$HERE:/job:ro" -e PYTHONPATH=/deps/$deps -e PYTHONDONTWRITEBYTECODE=1 \
    "${opts[@]}" $IMG python /job/train.py "$1" >"$OUT/$name.log" 2>&1
  echo "exit_code=$?" >"$OUT/$name.exit"
}
job disk torch --tmpfs /scratch:size=64m -- disk &
job perm torch --user 1000:1000 --tmpfs /checkpoints:mode=755,uid=0 -- perm &
job shm  torch --shm-size 64m -- shm &
job net  torch --network none -e DATASET_URL=https://datasets.example.org/corpus/train-00000.parquet -- net &
job abi  abi -- abi &
wait
tail -n 2 "$OUT"/*.log; cat "$OUT"/*.exit
