#!/usr/bin/env bash
# Record driver and library versions for the env MCP server. Call it at the start of a batch script.
set -uo pipefail
out=${CLUSTERMEDIC_LOG_ROOT:-.}/${SLURM_JOB_ID:-local}.versions.json
python3 - "$out" <<'PY'
import importlib.metadata as md, json, platform, subprocess, sys
versions = {"python": platform.python_version()}
try:
    q = ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"]
    versions["nvidia_driver"] = subprocess.run(q, capture_output=True, text=True, timeout=10).stdout.split("\n")[0].strip()
except OSError:
    pass
for name in ("torch", "numpy", "transformers", "vllm", "flash-attn", "pandas", "accelerate", "deepspeed"):
    try:
        versions[name] = md.version(name)
    except md.PackageNotFoundError:
        pass
json.dump(versions, open(sys.argv[1], "w"), indent=1)
PY
