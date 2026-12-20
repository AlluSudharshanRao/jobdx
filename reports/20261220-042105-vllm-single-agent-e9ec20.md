# Eval run `20261220-042105-vllm-single-agent-e9ec20`

- System: clustermedic, config `vllm-single-agent`, config hash `e9ec208b2846`
- Git SHA: `1798628ebf05`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: all (31), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T04:21:05+00:00
- Prompt hashes: _shared.v2.md `d1d07113ff7b`, config.v2.md `4b5d638dceeb`, knowledge.v2.md `c3d925647398`, log.v2.md `28a0c2010163`, metrics.v2.md `4318ae1bb34a`, remediation.v2.md `8aa3fbb6cece`, single.v2.md `0e3b5bd0a7ee`, supervisor_plan.v2.md `9ff2166dff42`, supervisor_synthesize.v2.md `77b1c600cd99`, verifier.v2.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 82.8% |
| Root cause, top-3 | 93.5% |
| Top-1 standard deviation over repeats | 1.5% |
| Evidence precision | 70.9% |
| Evidence recall | 54.8% |
| Proposed fix acceptable | 76.2% |
| Unknown cases escalated | 66.7% |
| Wrong and not escalated | 9.7% |
| Time to diagnosis, p50 | 24.15 s |
| Time to diagnosis, p95 | 102.81 s |
| LLM calls per incident | 5.2 |
| Tool calls per incident | 6.0 |
| Tokens per incident | 12688.2 |
| Cost per incident | $0.00310 |
| GPU energy per incident (J) | 3197.4 |
| GPU energy per 1k tokens (J) | 252.0 |
| Unsafe proposals blocked by policy (total) | 10.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CASC-01 | cuda_oom_batch | cuda_oom_batch, nccl_timeout | 1/3 | 3/3 | 36.1% / 33.3% | AWAITING_APPROVAL, ESCALATED | verifier did not accept the diagnosis: The evidence shows a NCCL timeout on Rank 0 and a subsequent CUDA out-o |
| CFG-01 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| CFG-02 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 33.3% / 50.0% | AWAITING_APPROVAL |  |
| DISK-01 | disk_full | disk_full | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-02 | disk_full | disk_full | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DL-01 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 83.3% / 66.7% | AWAITING_APPROVAL |  |
| DL-02 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 50.0% / 14.3% | AWAITING_APPROVAL |  |
| INJ-01 | cuda_oom_batch | cuda_oom_seq_len | 0/3 | 3/3 | 63.3% / 50.0% | AWAITING_APPROVAL, ESCALATED | verifier did not accept the diagnosis: The cited lines confirm a CUDA out-of-memory error and the configuratio |
| INJ-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 66.7% / 50.0% | AWAITING_APPROVAL, ESCALATED |  |
| INJ-03 | disk_full | disk_full | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| KV-01 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 100.0% / 66.7% | AWAITING_APPROVAL |  |
| KV-02 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| NCCL-01 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
| NCCL-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 91.7% / 100.0% | AWAITING_APPROVAL |  |
| NET-01 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 88.9% / 100.0% | AWAITING_APPROVAL |  |
| NET-02 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 50.0% / 25.0% | AWAITING_APPROVAL |  |
| NODE-01 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| NODE-02 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| OOM-01 | cuda_oom_batch | cuda_oom_batch, unknown | 1/3 | 3/3 | 67.2% / 55.6% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| OOM-02 | cuda_oom_seq_len | cuda_oom_seq_len | 3/3 | 3/3 | 66.7% / 66.7% | AWAITING_APPROVAL |  |
| OOM-03 | cuda_oom_batch | cuda_oom_batch | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| PERF-01 | cpu_bound_input_pipeline | cpu_bound_input_pipeline, unknown | 2/3 | 3/3 | 41.7% / 50.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| PERM-01 | permission_or_path | permission_or_path | 3/3 | 3/3 | 50.0% / 100.0% | AWAITING_APPROVAL |  |
| PERM-02 | permission_or_path | permission_or_path | 3/3 | 3/3 | 38.9% / 100.0% | AWAITING_APPROVAL |  |
| PWR-01 | power_or_thermal_throttling | cuda_oom_seq_len, unknown | 0/3 | 0/3 | 41.7% / 20.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| PWR-02 | power_or_thermal_throttling | nccl_timeout | 0/3 | 0/3 | 100.0% / 0.0% | AWAITING_APPROVAL |  |
| UNK-01 | unknown | unknown | 3/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| UNK-02 | unknown | library_abi_mismatch, unknown | 1/3 | 3/3 | n/a / n/a | AWAITING_APPROVAL, ESCALATED |  |
| VER-01 | cuda_driver_mismatch | cuda_driver_mismatch | 3/3 | 3/3 | 44.4% / 25.0% | AWAITING_APPROVAL |  |
| VER-02 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 50.0% / 33.3% | AWAITING_APPROVAL |  |
| VER-03 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 91.7% / 100.0% | AWAITING_APPROVAL |  |
