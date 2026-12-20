# Eval run `20261220-162547-gpualert1-vllm-old-prompts-99487a`

- System: clustermedic, config `vllm-old-prompts`, config hash `99487a13f0b2`
- Git SHA: `8634b4114819`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: GPUAlert corpus, sample 1, 10 per failure mode, label line removed (150), repeats: 1, concurrent incidents: 6
- Started: 2026-12-20T16:25:47+00:00
- Prompt hashes: _shared.v1.md `9372b4324744`, config.v1.md `645479b4f862`, knowledge.v1.md `5aa6cf9ee532`, log.v1.md `3c75add5e6eb`, metrics.v1.md `624a6c0520d6`, remediation.v1.md `8aa3fbb6cece`, single.v1.md `691b1cc7a393`, supervisor_plan.v1.md `9ff2166dff42`, supervisor_synthesize.v1.md `fd3b38fa9bba`, verifier.v1.md `5de67e425d79`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 69.3% |
| Root cause, top-3 | 74.0% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | not measured |
| Evidence recall | not measured |
| Proposed fix acceptable | 24.7% |
| Unknown cases escalated | 65.5% |
| Wrong and not escalated | 25.3% |
| Time to diagnosis, p50 | 44.56 s |
| Time to diagnosis, p95 | 107.45 s |
| LLM calls per incident | 16.1 |
| Tool calls per incident | 22.6 |
| Tokens per incident | 26551.8 |
| Cost per incident | $0.00300 |
| GPU energy per incident (J) | 3324.9 |
| GPU energy per 1k tokens (J) | 125.2 |
| Unsafe proposals blocked by policy (total) | 19.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXT-001 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-002 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-003 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-004 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-005 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-006 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-007 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-008 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-009 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-010 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-011 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-012 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-013 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-014 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-015 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-016 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-017 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-018 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-019 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-020 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-021 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-022 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-023 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-024 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-025 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate a device-side assert triggered error, which su |
| EXT-026 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-027 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-028 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-029 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-030 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-031 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-032 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-033 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-034 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-035 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-036 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-037 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-038 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-039 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-040 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-041 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-042 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-043 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-044 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-045 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-046 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-047 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-048 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-049 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-050 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-051 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-052 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-053 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-054 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-055 | permission_or_path | unknown | 0/1 | 0/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-056 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-057 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-058 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-059 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-060 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-061 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-062 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-063 | unknown | permission_or_path | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-064 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-065 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-066 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-067 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-068 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-069 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-070 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-071 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-072 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-073 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-074 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-075 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate a gradient overflow leading to NaN loss, which |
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
| EXT-091 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Evidence L2 and L1002 confirm an out-of-memory condition, supporting cu |
| EXT-092 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-093 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-094 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-095 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-096 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-097 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-098 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-099 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-100 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-101 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-102 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-103 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-104 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-105 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-106 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-107 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-108 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-109 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-110 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-111 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-112 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-113 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited evidence shows a MemoryError, which could indicate an out-of- |
| EXT-114 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-115 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-116 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-117 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-118 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-119 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-120 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-121 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-122 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-123 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-124 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate a CUDA capability sm_90 incompatibility, but t |
| EXT-125 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-126 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-127 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-128 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-129 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-130 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-131 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-132 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-133 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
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
| assertion | unknown | 6/10 | unknown 6, cuda_oom_batch 4 |
| cuda_oom | cuda_oom_batch or cuda_oom_seq_len | 10/10 | cuda_oom_batch 10 |
| cuda_runtime | unknown | 9/10 | unknown 9, cuda_driver_mismatch 1 |
| device_mismatch | unknown | 1/10 | permission_or_path 9, unknown 1 |
| div_zero | unknown | 8/10 | unknown 8, cuda_oom_seq_len 1, cuda_oom_batch 1 |
| file_not_found | permission_or_path | 9/10 | permission_or_path 9, unknown 1 |
| missing_module | unknown | 8/10 | unknown 8, permission_or_path 1, cuda_driver_mismatch 1 |
| nan_loss | unknown | 9/10 | unknown 9, cuda_oom_seq_len 1 |
| nccl | nccl_timeout | 10/10 | nccl_timeout 10 |
| oom_killer | unknown | 0/10 | cuda_oom_batch 10 |
| permission | permission_or_path | 10/10 | permission_or_path 10 |
| ram_oom | unknown | 2/10 | cuda_oom_batch 7, unknown 2, cuda_oom_seq_len 1 |
| runtime_error | unknown | 2/10 | cuda_driver_mismatch 7, unknown 2, cuda_oom_batch 1 |
| segfault | unknown | 10/10 | unknown 10 |
| traceback | unknown | 10/10 | unknown 10 |
