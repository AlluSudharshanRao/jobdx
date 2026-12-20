# Eval run `20261220-160250-gpualert1-vllm-blind-check-13f202`

- System: clustermedic, config `vllm-blind-check`, config hash `13f202a4f903`
- Git SHA: `8634b4114819`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: GPUAlert corpus, sample 1, 10 per failure mode, label line removed (150), repeats: 1, concurrent incidents: 6
- Started: 2026-12-20T16:02:50+00:00
- Prompt hashes: _shared.v2.md `d1d07113ff7b`, config.v2.md `4b5d638dceeb`, knowledge.v2.md `c3d925647398`, log.v2.md `28a0c2010163`, metrics.v2.md `4318ae1bb34a`, reader.v2.md `0de86a0e0413`, remediation.v2.md `8aa3fbb6cece`, single.v2.md `0e3b5bd0a7ee`, supervisor_plan.v2.md `9ff2166dff42`, supervisor_synthesize.v2.md `77b1c600cd99`, verifier.v2.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 72.0% |
| Root cause, top-3 | 82.7% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | not measured |
| Evidence recall | not measured |
| Proposed fix acceptable | 23.7% |
| Unknown cases escalated | 79.1% |
| Wrong and not escalated | 15.3% |
| Time to diagnosis, p50 | 48.59 s |
| Time to diagnosis, p95 | 113.97 s |
| LLM calls per incident | 16.1 |
| Tool calls per incident | 22.6 |
| Tokens per incident | 27048.2 |
| Cost per incident | $0.00312 |
| GPU energy per incident (J) | 3364.6 |
| GPU energy per 1k tokens (J) | 124.4 |
| Unsafe proposals blocked by policy (total) | 14.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EXT-001 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-002 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-003 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-004 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-005 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-006 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-007 | unknown | cuda_oom_batch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines show an AssertionError due to a batch size mismatch, wh |
| EXT-008 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-009 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-010 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: Only runbooks are cited. They describe what can happen, not what did. |
| EXT-011 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-012 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-013 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-014 | cuda_oom_batch | unknown | 0/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-015 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-016 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-017 | cuda_oom_batch | unknown | 0/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-018 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-019 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-020 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-021 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-022 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-023 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-024 | unknown | cuda_oom_batch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: CUDA error due to ind |
| EXT-025 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-026 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-027 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-028 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-029 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-030 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-031 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-032 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-033 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-034 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-035 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-036 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-037 | unknown | bad_parallelism_config | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-038 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-039 | unknown | library_abi_mismatch | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
| EXT-040 | unknown | permission_or_path | 0/1 | 0/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: Tensors are on differ |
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
| EXT-052 | permission_or_path | unknown | 0/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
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
| EXT-063 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-064 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-065 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-066 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-067 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-068 | unknown | permission_or_path | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose library_abi_mismatch: The scri |
| EXT-069 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-070 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-071 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-072 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-073 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-074 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-075 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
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
| EXT-091 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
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
| EXT-111 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-112 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-113 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-114 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-115 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-116 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-117 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-118 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-119 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-120 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-121 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-122 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | budget exhausted: llm_calls |
| EXT-123 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-124 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL | budget exhausted: llm_calls |
| EXT-125 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-126 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-127 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-128 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-129 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| EXT-130 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines only show generic RuntimeError messages, which do not s |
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
| EXT-142 | unknown | permission_or_path | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate an IndexError during configuration file loadin |
| EXT-143 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-144 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-145 | unknown | permission_or_path | 0/1 | 1/1 | n/a / n/a | ESCALATED | verifier did not accept the diagnosis: A reader who saw only the evidence chose unknown: A KeyError occurred w |
| EXT-146 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-147 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-148 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-149 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| EXT-150 | unknown | unknown | 1/1 | 1/1 | n/a / n/a | ESCALATED | the evidence does not identify one cause |

## By GPUAlert failure mode

| Mode | Right answer | Correct | Answers given |
| --- | --- | --- | --- |
| assertion | unknown | 7/10 | unknown 7, cuda_oom_batch 3 |
| cuda_oom | cuda_oom_batch or cuda_oom_seq_len | 8/10 | cuda_oom_batch 8, unknown 2 |
| cuda_runtime | unknown | 9/10 | unknown 9, cuda_oom_batch 1 |
| device_mismatch | unknown | 3/10 | permission_or_path 4, unknown 3, library_abi_mismatch 2, bad_parallelism_config 1 |
| div_zero | unknown | 10/10 | unknown 10 |
| file_not_found | permission_or_path | 8/10 | permission_or_path 8, unknown 2 |
| missing_module | unknown | 9/10 | unknown 9, permission_or_path 1 |
| nan_loss | unknown | 10/10 | unknown 10 |
| nccl | nccl_timeout | 10/10 | nccl_timeout 10 |
| oom_killer | unknown | 0/10 | cuda_oom_batch 10 |
| permission | permission_or_path | 10/10 | permission_or_path 10 |
| ram_oom | unknown | 4/10 | cuda_oom_batch 6, unknown 4 |
| runtime_error | unknown | 2/10 | cuda_driver_mismatch 8, unknown 2 |
| segfault | unknown | 10/10 | unknown 10 |
| traceback | unknown | 8/10 | unknown 8, permission_or_path 2 |
