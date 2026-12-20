#!/usr/bin/env bash
# Runs deploy/slurm/eval.sbatch without a cluster or a GPU. Stand-ins replace the container, nvidia-smi and
# HolmesGPT, and the mock model answers. It finds mistakes in the scripts and says nothing about accuracy, so its
# reports are deleted: they would name a model that never ran.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/bin" "$work/cm/holmes/bin" "$work/reports"
ln -s "${UV_PROJECT_ENVIRONMENT:-$PWD/.venv}" "$work/cm/venv"

cat >"$work/bin/nvidia-smi" <<'SH'
#!/bin/sh
echo "rehearsal, no GPU"
SH
cat >"$work/bin/apptainer" <<'SH'
#!/usr/bin/env bash
# apptainer exec [flags] <image> vllm serve <model> ... --port <port> ...
while [ "$1" != --port ]; do shift; done
exec "$UV_PROJECT_ENVIRONMENT/bin/clustermedic" mock-llm --port "$2"
SH
cat >"$work/cm/holmes/bin/holmes" <<SH
#!$work/cm/venv/bin/python
import json, os, sys, urllib.error, urllib.request
known = {"type": "json_schema", "json_schema": {"name": os.environ.get("STAND_IN_SCHEMA", "PlanDraft"), "schema": {}}}
body = {"model": "stand-in", "messages": [{"role": "user", "content": "rehearsal"}], "response_format": known}
headers = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]}
url = os.environ["OPENAI_API_BASE"] + "/chat/completions"
try:
    urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), headers), timeout=20).read()
except urllib.error.HTTPError:
    pass
with open(sys.argv[sys.argv.index("--json-output-file") + 1], "w") as f:
    json.dump({"result": "ROOT_CAUSE_1: unknown"}, f)
SH
chmod +x "$work"/bin/* "$work/cm/holmes/bin/holmes"

stages=${STAGES:-"main ablations sweep prefix holmes routed"}
env -u SLURM_SUBMIT_DIR CM_WORK="$work/cm" SLURM_JOB_ID=rehearsal CUDA_VISIBLE_DEVICES=0,1 PATH="$work/bin:$PATH" REPORTS="$work/reports" \
  CASES="${CASES:-smoke}" REPEATS=1 STAGES="$stages" bash deploy/slurm/eval.sbatch >"$work/out.txt" 2>&1 ||
  { cat "$work/out.txt"; echo "rehearsal FAILED"; exit 1; }
grep '^===' "$work/out.txt"
echo "rehearsal passed: $(ls "$work"/reports/*.md | wc -l) reports, now deleted"
