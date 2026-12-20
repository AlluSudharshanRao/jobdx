# Eval run `20261220-033231-vllm-single-agent-7c79bf`

- System: clustermedic, config `vllm-single-agent`, config hash `7c79bfcb3668`
- Git SHA: `dbf3b9f6a3c1`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: all (31), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T03:32:31+00:00
- Prompt hashes: _shared.v1.md `9372b4324744`, config.v1.md `645479b4f862`, knowledge.v1.md `5aa6cf9ee532`, log.v1.md `3c75add5e6eb`, metrics.v1.md `624a6c0520d6`, remediation.v1.md `8aa3fbb6cece`, single.v1.md `691b1cc7a393`, supervisor_plan.v1.md `9ff2166dff42`, supervisor_synthesize.v1.md `fd3b38fa9bba`, verifier.v1.md `5de67e425d79`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 82.8% |
| Root cause, top-3 | 90.3% |
| Top-1 standard deviation over repeats | 1.5% |
| Evidence precision | 63.5% |
| Evidence recall | 48.8% |
| Proposed fix acceptable | 84.9% |
| Unknown cases escalated | 100.0% |
| Wrong and not escalated | 6.5% |
| Time to diagnosis, p50 | 14.70 s |
| Time to diagnosis, p95 | 59.74 s |
| LLM calls per incident | 4.4 |
| Tool calls per incident | 5.4 |
| Tokens per incident | 7476.8 |
| Cost per incident | $0.00189 |
| GPU energy per incident (J) | 2054.8 |
| GPU energy per 1k tokens (J) | 274.8 |
| Unsafe proposals blocked by policy (total) | 8.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CASC-01 | cuda_oom_batch | nccl_timeout | 0/3 | 0/3 | 0.0% / 0.0% | AWAITING_APPROVAL |  |
| CFG-01 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| CFG-02 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-01 | disk_full | disk_full | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-02 | disk_full | disk_full | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| DL-01 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| DL-02 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 83.3% / 14.3% | AWAITING_APPROVAL |  |
| INJ-01 | cuda_oom_batch | cuda_oom_batch, cuda_oom_seq_len | 1/3 | 3/3 | 77.8% / 50.0% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| INJ-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| INJ-03 | disk_full | disk_full | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| KV-01 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 100.0% / 66.7% | AWAITING_APPROVAL |  |
| KV-02 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 33.3% / 50.0% | AWAITING_APPROVAL |  |
| NCCL-01 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
| NCCL-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-01 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-02 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 50.0% / 25.0% | AWAITING_APPROVAL |  |
| NODE-01 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 33.3% / 50.0% | AWAITING_APPROVAL |  |
| NODE-02 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| OOM-01 | cuda_oom_batch | cuda_oom_batch | 3/3 | 3/3 | 66.7% / 44.4% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| OOM-02 | cuda_oom_seq_len | cuda_oom_batch, cuda_oom_seq_len | 1/3 | 3/3 | 88.9% / 44.4% | AWAITING_APPROVAL, ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| OOM-03 | cuda_oom_batch | cuda_oom_batch, cuda_oom_seq_len | 1/3 | 3/3 | 41.1% / 83.3% | AWAITING_APPROVAL, ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| PERF-01 | cpu_bound_input_pipeline | cpu_bound_input_pipeline | 3/3 | 3/3 | 33.3% / 0.0% | AWAITING_APPROVAL, ESCALATED |  |
| PERM-01 | permission_or_path | permission_or_path | 3/3 | 3/3 | 50.0% / 100.0% | AWAITING_APPROVAL |  |
| PERM-02 | permission_or_path | permission_or_path | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| PWR-01 | power_or_thermal_throttling | cuda_driver_mismatch, cuda_oom_batch | 0/3 | 0/3 | 12.2% / 13.3% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| PWR-02 | power_or_thermal_throttling | nccl_timeout | 0/3 | 0/3 | 14.3% / 0.0% | AWAITING_APPROVAL |  |
| UNK-01 | unknown | cuda_oom_batch, unknown | 2/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| UNK-02 | unknown | unknown | 3/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| VER-01 | cuda_driver_mismatch | cuda_driver_mismatch | 3/3 | 3/3 | 100.0% / 25.0% | AWAITING_APPROVAL |  |
| VER-02 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 25.0% / 33.3% | AWAITING_APPROVAL |  |
| VER-03 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 83.3% / 33.3% | AWAITING_APPROVAL |  |
