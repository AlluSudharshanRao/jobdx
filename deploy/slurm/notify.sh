#!/usr/bin/env bash
# Slurm job-failure hook. Call it from EpilogSlurmctld, or at the end of a batch script:
#   trap '/path/notify.sh $?' EXIT
# Needs CLUSTERMEDIC_URL and CLUSTERMEDIC_API_KEY (a key with the ingest role).
set -euo pipefail
code=${1:-${SLURM_JOB_EXIT_CODE:-0}}
[ "$code" != 0 ] || exit 0
python3 - "$code" <<'PY'
import json, os, sys, urllib.request
env = os.environ.get
body = {"job_id": env("SLURM_JOB_ID", ""), "state": "FAILED", "exit_code": sys.argv[1],
        "job_name": env("SLURM_JOB_NAME", ""), "node": env("SLURMD_NODENAME") or env("SLURM_JOB_NODELIST")}
request = urllib.request.Request(env("CLUSTERMEDIC_URL") + "/v1/webhooks/slurm", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "X-API-Key": env("CLUSTERMEDIC_API_KEY")})
print(urllib.request.urlopen(request, timeout=10).status)
PY
