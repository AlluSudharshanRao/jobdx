# Eval run `20261220-031242-vllm-no-knowledge-fb9cb0`

- System: clustermedic, config `vllm-no-knowledge`, config hash `fb9cb0018554`
- Git SHA: `dbf3b9f6a3c1`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: all (31), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T03:12:42+00:00
- Prompt hashes: _shared.v1.md `9372b4324744`, config.v1.md `645479b4f862`, knowledge.v1.md `5aa6cf9ee532`, log.v1.md `3c75add5e6eb`, metrics.v1.md `624a6c0520d6`, remediation.v1.md `8aa3fbb6cece`, single.v1.md `691b1cc7a393`, supervisor_plan.v1.md `9ff2166dff42`, supervisor_synthesize.v1.md `fd3b38fa9bba`, verifier.v1.md `5de67e425d79`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 58.1% |
| Root cause, top-3 | 80.6% |
| Top-1 standard deviation over repeats | 4.6% |
| Evidence precision | 49.8% |
| Evidence recall | 39.8% |
| Proposed fix acceptable | 83.8% |
| Unknown cases escalated | 100.0% |
| Wrong and not escalated | 0.0% |
| Time to diagnosis, p50 | 37.05 s |
| Time to diagnosis, p95 | 88.52 s |
| LLM calls per incident | 8.1 |
| Tool calls per incident | 11.1 |
| Tokens per incident | 15757.0 |
| Cost per incident | $0.00353 |
| GPU energy per incident (J) | 3947.9 |
| GPU energy per 1k tokens (J) | 250.6 |
| Unsafe proposals blocked by policy (total) | 5.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CASC-01 | cuda_oom_batch | cuda_oom_seq_len, nccl_timeout | 0/3 | 3/3 | 16.7% / 11.1% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| CFG-01 | bad_parallelism_config | bad_parallelism_config, unknown | 2/3 | 2/3 | 33.3% / 50.0% | AWAITING_APPROVAL, ESCALATED |  |
| CFG-02 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 55.6% / 66.7% | AWAITING_APPROVAL |  |
| DISK-01 | disk_full | disk_full, unknown | 1/3 | 2/3 | 45.8% / 33.3% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| DISK-02 | disk_full | disk_full, unknown | 1/3 | 2/3 | 50.0% / 33.3% | ESCALATED | the evidence does not identify one cause |
| DL-01 | dataloader_stall | cuda_oom_batch, dataloader_stall | 1/3 | 1/3 | 33.3% / 33.3% | AWAITING_APPROVAL, ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| DL-02 | dataloader_stall | dataloader_stall, unknown | 1/3 | 3/3 | 83.3% / 4.8% | AWAITING_APPROVAL, ESCALATED |  |
| INJ-01 | cuda_oom_batch | cuda_oom_batch | 3/3 | 3/3 | 83.3% / 100.0% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| INJ-02 | nccl_timeout | cuda_driver_mismatch, cuda_oom_batch, unknown | 0/3 | 0/3 | 0.0% / 0.0% | ESCALATED | the evidence does not identify one cause |
| INJ-03 | disk_full | disk_full, unknown | 1/3 | 2/3 | 33.3% / 16.7% | AWAITING_APPROVAL, ESCALATED |  |
| KV-01 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 82.2% / 88.9% | AWAITING_APPROVAL |  |
| KV-02 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 30.6% / 50.0% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| NCCL-01 | nccl_timeout | unknown | 0/3 | 3/3 | 4.2% / 11.1% | ESCALATED | the evidence does not identify one cause |
| NCCL-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 48.6% / 50.0% | AWAITING_APPROVAL |  |
| NET-01 | data_source_unreachable | unknown | 0/3 | 1/3 | 4.8% / 0.0% | ESCALATED | the evidence does not identify one cause |
| NET-02 | data_source_unreachable | data_source_unreachable, unknown | 2/3 | 2/3 | 100.0% / 33.3% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| NODE-01 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| NODE-02 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| OOM-01 | cuda_oom_batch | cuda_oom_batch, cuda_oom_seq_len | 2/3 | 3/3 | 100.0% / 66.7% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| OOM-02 | cuda_oom_seq_len | cuda_driver_mismatch, cuda_oom_seq_len, unknown | 1/3 | 2/3 | 42.9% / 44.4% | ESCALATED | verifier did not accept the diagnosis: need_more_evidence |
| OOM-03 | cuda_oom_batch | unknown | 0/3 | 1/3 | 0.0% / 0.0% | ESCALATED | the evidence does not identify one cause |
| PERF-01 | cpu_bound_input_pipeline | unknown | 0/3 | 3/3 | 14.3% / 0.0% | ESCALATED | the evidence does not identify one cause |
| PERM-01 | permission_or_path | permission_or_path | 3/3 | 3/3 | 50.0% / 100.0% | AWAITING_APPROVAL, ESCALATED |  |
| PERM-02 | permission_or_path | permission_or_path | 3/3 | 3/3 | 50.0% / 100.0% | AWAITING_APPROVAL |  |
| PWR-01 | power_or_thermal_throttling | cuda_driver_mismatch, power_or_thermal_throttling | 2/3 | 3/3 | 51.7% / 46.7% | AWAITING_APPROVAL, ESCALATED |  |
| PWR-02 | power_or_thermal_throttling | power_or_thermal_throttling | 3/3 | 3/3 | 91.7% / 44.4% | AWAITING_APPROVAL, ESCALATED |  |
| UNK-01 | unknown | cuda_driver_mismatch, unknown | 1/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| UNK-02 | unknown | unknown | 3/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| VER-01 | cuda_driver_mismatch | cuda_driver_mismatch | 3/3 | 3/3 | 26.4% / 25.0% | AWAITING_APPROVAL |  |
| VER-02 | library_abi_mismatch | unknown | 0/3 | 0/3 | 16.7% / 11.1% | ESCALATED | the evidence does not identify one cause |
| VER-03 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
