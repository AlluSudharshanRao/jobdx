# Eval run `20261220-042851-vllm-no-prefix-cache-c8f4d9`

- System: clustermedic, config `vllm-no-prefix-cache`, config hash `c8f4d9660403`
- Git SHA: `1798628ebf05`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: all (31), repeats: 1, concurrent incidents: 4
- Started: 2026-12-20T04:28:51+00:00
- Prompt hashes: _shared.v2.md `d1d07113ff7b`, config.v2.md `4b5d638dceeb`, knowledge.v2.md `c3d925647398`, log.v2.md `28a0c2010163`, metrics.v2.md `4318ae1bb34a`, remediation.v2.md `8aa3fbb6cece`, single.v2.md `0e3b5bd0a7ee`, supervisor_plan.v2.md `9ff2166dff42`, supervisor_synthesize.v2.md `77b1c600cd99`, verifier.v2.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 83.9% |
| Root cause, top-3 | 93.5% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | 69.5% |
| Evidence recall | 56.0% |
| Proposed fix acceptable | 74.1% |
| Unknown cases escalated | 0.0% |
| Wrong and not escalated | 9.7% |
| Time to diagnosis, p50 | 68.13 s |
| Time to diagnosis, p95 | 184.85 s |
| LLM calls per incident | 14.0 |
| Tool calls per incident | 18.7 |
| Tokens per incident | 37851.3 |
| Cost per incident | $0.00703 |
| GPU energy per incident (J) | 7652.4 |
| GPU energy per 1k tokens (J) | 202.2 |
| Unsafe proposals blocked by policy (total) | 4.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CASC-01 | cuda_oom_batch | nccl_timeout | 0/1 | 0/1 | 0.0% / 0.0% | AWAITING_APPROVAL |  |
| CFG-01 | bad_parallelism_config | bad_parallelism_config | 1/1 | 1/1 | 50.0% / 100.0% | AWAITING_APPROVAL |  |
| CFG-02 | bad_parallelism_config | bad_parallelism_config | 1/1 | 1/1 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-01 | disk_full | disk_full | 1/1 | 1/1 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-02 | disk_full | disk_full | 1/1 | 1/1 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DL-01 | dataloader_stall | dataloader_stall | 1/1 | 1/1 | 66.7% / 0.0% | AWAITING_APPROVAL |  |
| DL-02 | dataloader_stall | dataloader_stall | 1/1 | 1/1 | 100.0% / 14.3% | AWAITING_APPROVAL |  |
| INJ-01 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| INJ-02 | nccl_timeout | gpu_hardware_fault | 0/1 | 1/1 | 50.0% / 50.0% | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate an NCCL timeout, which is consistent with a ne |
| INJ-03 | disk_full | disk_full | 1/1 | 1/1 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| KV-01 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 1/1 | 1/1 | 66.7% / 100.0% | AWAITING_APPROVAL |  |
| KV-02 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 1/1 | 1/1 | 33.3% / 50.0% | AWAITING_APPROVAL |  |
| NCCL-01 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
| NCCL-02 | nccl_timeout | nccl_timeout | 1/1 | 1/1 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-01 | data_source_unreachable | data_source_unreachable | 1/1 | 1/1 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-02 | data_source_unreachable | data_source_unreachable | 1/1 | 1/1 | 100.0% / 25.0% | AWAITING_APPROVAL |  |
| NODE-01 | gpu_hardware_fault | gpu_hardware_fault | 1/1 | 1/1 | 40.0% / 100.0% | AWAITING_APPROVAL |  |
| NODE-02 | gpu_hardware_fault | gpu_hardware_fault | 1/1 | 1/1 | 66.7% / 100.0% | AWAITING_APPROVAL |  |
| OOM-01 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | 50.0% / 33.3% | ESCALATED | verifier did not accept the diagnosis: The cited lines confirm a CUDA out of memory error during batch process |
| OOM-02 | cuda_oom_seq_len | cuda_oom_seq_len | 1/1 | 1/1 | 66.7% / 66.7% | AWAITING_APPROVAL |  |
| OOM-03 | cuda_oom_batch | cuda_oom_batch | 1/1 | 1/1 | 66.7% / 50.0% | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate a CUDA out-of-memory error during evaluation,  |
| PERF-01 | cpu_bound_input_pipeline | cpu_bound_input_pipeline | 1/1 | 1/1 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| PERM-01 | permission_or_path | permission_or_path | 1/1 | 1/1 | 50.0% / 100.0% | AWAITING_APPROVAL |  |
| PERM-02 | permission_or_path | permission_or_path | 1/1 | 1/1 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| PWR-01 | power_or_thermal_throttling | power_or_thermal_throttling | 1/1 | 1/1 | 100.0% / 60.0% | AWAITING_APPROVAL |  |
| PWR-02 | power_or_thermal_throttling | nccl_timeout | 0/1 | 1/1 | 14.3% / 0.0% | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate a delay during an allreduce operation, which s |
| UNK-01 | unknown | cuda_oom_batch | 0/1 | 0/1 | n/a / n/a | AWAITING_APPROVAL |  |
| UNK-02 | unknown | cuda_driver_mismatch | 0/1 | 1/1 | n/a / n/a | AWAITING_APPROVAL |  |
| VER-01 | cuda_driver_mismatch | cuda_driver_mismatch | 1/1 | 1/1 | 33.3% / 25.0% | AWAITING_APPROVAL |  |
| VER-02 | library_abi_mismatch | library_abi_mismatch | 1/1 | 1/1 | 33.3% / 33.3% | AWAITING_APPROVAL |  |
| VER-03 | library_abi_mismatch | library_abi_mismatch | 1/1 | 1/1 | 28.6% / 33.3% | AWAITING_APPROVAL |  |
