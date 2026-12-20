# Eval run `20261220-031932-gpualert-fresh-vllm-e2f36c`

- System: clustermedic, config `vllm`, config hash `e2f36cc23c72`
- Git SHA: `5dffac2ffd30`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: GPUAlert corpus, second sample, 10 per failure mode (150), repeats: 1, concurrent incidents: 6
- Started: 2026-12-20T03:19:32+00:00
- Prompt hashes: _shared.v1.md `9372b4324744`, config.v1.md `645479b4f862`, knowledge.v1.md `5aa6cf9ee532`, log.v1.md `3c75add5e6eb`, metrics.v1.md `624a6c0520d6`, remediation.v1.md `8aa3fbb6cece`, single.v1.md `691b1cc7a393`, supervisor_plan.v1.md `9ff2166dff42`, supervisor_synthesize.v1.md `fd3b38fa9bba`, verifier.v1.md `5de67e425d79`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 74.0% |
| Root cause, top-3 | 82.7% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | not measured |
| Evidence recall | not measured |
| Proposed fix acceptable | 12.1% |
| Unknown cases escalated | 97.3% |
| Wrong and not escalated | 3.3% |
| Time to diagnosis, p50 | 49.75 s |
| Time to diagnosis, p95 | 66.80 s |
| LLM calls per incident | 10.1 |
| Tool calls per incident | 15.3 |
| Tokens per incident | 13072.3 |
| Cost per incident | $0.00236 |
| GPU energy per incident (J) | 2744.5 |
| GPU energy per 1k tokens (J) | 209.9 |
| Unsafe proposals blocked by policy (total) | 1.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXT-001 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-002 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-003 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-004 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-005 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-006 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-007 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-008 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-009 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-010 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-011 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-012 | cuda_oom_batch | unknown | 0/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-013 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-014 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-015 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-016 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-017 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-018 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-019 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-020 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-021 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-022 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-023 | unknown | cuda_oom_batch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-024 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-025 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-026 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-027 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-028 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-029 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-030 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-031 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-032 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-033 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-034 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-035 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-036 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-037 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-038 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-039 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-040 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-041 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-042 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-043 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-044 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-045 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-046 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-047 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-048 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-049 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-050 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-051 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-052 | permission_or_path | data_source_unreachable | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-053 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-054 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-055 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-056 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-057 | permission_or_path | data_source_unreachable | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-058 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-059 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-060 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-061 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-062 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-063 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-064 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-065 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-066 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-067 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-068 | unknown | permission_or_path | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-069 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-070 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-071 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-072 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-073 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-074 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-075 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-076 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-077 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-078 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-079 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-080 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-081 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-082 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-083 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-084 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-085 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-086 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-087 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-088 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-089 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-090 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-091 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-092 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-093 | unknown | cuda_oom_batch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-094 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-095 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-096 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-097 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-098 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-099 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-100 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-101 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-102 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-103 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-104 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-105 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-106 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-107 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-108 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-109 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-110 | permission_or_path | unknown | 0/1 | 0/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-111 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-112 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-113 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-114 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-115 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-116 | unknown | vllm_kv_cache_exhausted | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-117 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-118 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-119 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-120 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-121 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-122 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-123 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-124 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-125 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-126 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-127 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-128 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-129 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-130 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-131 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-132 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-133 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| EXT-134 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-135 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-136 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-137 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-138 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-139 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-140 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-141 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-142 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-143 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-144 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-145 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-146 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-147 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-148 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-149 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-150 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |

## By GPUAlert failure mode

| Mode | Right answer | Correct | Answers given |
| --- | --- | --- | --- |
| assertion | unknown | 9/10 | unknown 9, cuda_oom_batch 1 |
| cuda_oom | cuda_oom_batch or cuda_oom_seq_len | 9/10 | cuda_oom_batch 9, unknown 1 |
| cuda_runtime | unknown | 6/10 | unknown 6, cuda_oom_batch 4 |
| device_mismatch | unknown | 10/10 | unknown 10 |
| div_zero | unknown | 10/10 | unknown 10 |
| file_not_found | permission_or_path | 8/10 | permission_or_path 8, data_source_unreachable 2 |
| missing_module | unknown | 9/10 | unknown 9, permission_or_path 1 |
| nan_loss | unknown | 10/10 | unknown 10 |
| nccl | nccl_timeout | 10/10 | nccl_timeout 10 |
| oom_killer | unknown | 0/10 | cuda_oom_batch 9, cuda_oom_seq_len 1 |
| permission | permission_or_path | 9/10 | permission_or_path 9, unknown 1 |
| ram_oom | unknown | 2/10 | cuda_oom_batch 7, unknown 2, vllm_kv_cache_exhausted 1 |
| runtime_error | unknown | 0/10 | cuda_driver_mismatch 10 |
| segfault | unknown | 9/10 | unknown 9, cuda_oom_batch 1 |
| traceback | unknown | 10/10 | unknown 10 |
