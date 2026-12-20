# Eval run `20261220-171445-gpualert3-vllm-no-verifier-810c4f`

- System: clustermedic, config `vllm-no-verifier`, config hash `810c4ffe35f1`
- Git SHA: `d7d2016633cf`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: GPUAlert corpus, sample 3, 10 per failure mode, label line removed (150), repeats: 1, concurrent incidents: 6
- Started: 2026-12-20T17:14:45+00:00
- Prompt hashes: _shared.v3.md `9123881db10b`, config.v3.md `4b5d638dceeb`, knowledge.v3.md `c3d925647398`, log.v3.md `28a0c2010163`, metrics.v3.md `4318ae1bb34a`, reader.v3.md `0de86a0e0413`, remediation.v3.md `8aa3fbb6cece`, single.v3.md `0e3b5bd0a7ee`, supervisor_plan.v3.md `9ff2166dff42`, supervisor_synthesize.v3.md `77b1c600cd99`, verifier.v3.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 76.0% |
| Root cause, top-3 | 79.3% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | not measured |
| Evidence recall | not measured |
| Proposed fix acceptable | 28.9% |
| Unknown cases escalated | 67.3% |
| Wrong and not escalated | 24.0% |
| Time to diagnosis, p50 | 40.20 s |
| Time to diagnosis, p95 | 47.47 s |
| LLM calls per incident | 11.9 |
| Tool calls per incident | 14.7 |
| Tokens per incident | 19490.2 |
| Cost per incident | $0.00204 |
| GPU energy per incident (J) | 2359.8 |
| GPU energy per 1k tokens (J) | 121.1 |
| Unsafe proposals blocked by policy (total) | 8.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXT-001 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-002 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-003 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-004 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-005 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-006 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-007 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-008 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-009 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-010 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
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
| EXT-021 | unknown | gpu_hardware_fault | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-022 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-023 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-024 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-025 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-026 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-027 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-028 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-029 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-030 | unknown | cuda_oom_seq_len | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-031 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-032 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-033 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-034 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-035 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-036 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-037 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-038 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-039 | unknown | library_abi_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-040 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-041 | unknown | gpu_hardware_fault | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-042 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-043 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-044 | unknown | gpu_hardware_fault | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-045 | unknown | gpu_hardware_fault | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-046 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-047 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-048 | unknown | nccl_timeout | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-049 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-050 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-051 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-052 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-053 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-054 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-055 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-056 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-057 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-058 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-059 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-060 | permission_or_path | permission_or_path | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-061 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-062 | unknown | nccl_timeout | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-063 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-064 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-065 | unknown | nccl_timeout | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-066 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-067 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-068 | unknown | data_source_unreachable | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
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
| EXT-091 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-092 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-093 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-094 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-095 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-096 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-097 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-098 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-099 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-100 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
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
| EXT-111 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-112 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-113 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-114 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-115 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-116 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-117 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-118 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-119 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-120 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-121 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-122 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-123 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-124 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-125 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-126 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-127 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-128 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-129 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-130 | unknown | cuda_driver_mismatch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-131 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-132 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-133 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-134 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-135 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-136 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-137 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-138 | unknown | gpu_hardware_fault | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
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
| assertion | unknown | 8/10 | unknown 8, cuda_oom_batch 2 |
| cuda_oom | cuda_oom_batch or cuda_oom_seq_len | 10/10 | cuda_oom_batch 10 |
| cuda_runtime | unknown | 7/10 | unknown 7, cuda_oom_seq_len 2, gpu_hardware_fault 1 |
| device_mismatch | unknown | 2/10 | library_abi_mismatch 8, unknown 2 |
| div_zero | unknown | 6/10 | unknown 6, gpu_hardware_fault 3, nccl_timeout 1 |
| file_not_found | permission_or_path | 10/10 | permission_or_path 10 |
| missing_module | unknown | 6/10 | unknown 6, nccl_timeout 2, library_abi_mismatch 1, data_source_unreachable 1 |
| nan_loss | unknown | 10/10 | unknown 10 |
| nccl | nccl_timeout | 10/10 | nccl_timeout 10 |
| oom_killer | unknown | 6/10 | unknown 6, cuda_oom_batch 4 |
| permission | permission_or_path | 10/10 | permission_or_path 10 |
| ram_oom | unknown | 10/10 | unknown 10 |
| runtime_error | unknown | 0/10 | cuda_driver_mismatch 10 |
| segfault | unknown | 9/10 | unknown 9, gpu_hardware_fault 1 |
| traceback | unknown | 10/10 | unknown 10 |
