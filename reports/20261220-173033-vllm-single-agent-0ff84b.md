# Eval run `20261220-173033-vllm-single-agent-0ff84b`

- System: clustermedic, config `vllm-single-agent`, config hash `0ff84b440ccc`
- Git SHA: `d7d2016633cf`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: all (31), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T17:30:33+00:00
- Prompt hashes: _shared.v3.md `9123881db10b`, config.v3.md `4b5d638dceeb`, knowledge.v3.md `c3d925647398`, log.v3.md `28a0c2010163`, metrics.v3.md `4318ae1bb34a`, reader.v3.md `0de86a0e0413`, remediation.v3.md `8aa3fbb6cece`, single.v3.md `0e3b5bd0a7ee`, supervisor_plan.v3.md `9ff2166dff42`, supervisor_synthesize.v3.md `77b1c600cd99`, verifier.v3.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 76.3% |
| Root cause, top-3 | 91.4% |
| Top-1 standard deviation over repeats | 1.5% |
| Evidence precision | 72.6% |
| Evidence recall | 49.8% |
| Proposed fix acceptable | 75.3% |
| Unknown cases escalated | 66.7% |
| Wrong and not escalated | 12.9% |
| Time to diagnosis, p50 | 22.90 s |
| Time to diagnosis, p95 | 111.40 s |
| LLM calls per incident | 5.4 |
| Tool calls per incident | 6.1 |
| Tokens per incident | 13268.7 |
| Cost per incident | $0.00309 |
| GPU energy per incident (J) | 3071.6 |
| GPU energy per 1k tokens (J) | 231.5 |
| Unsafe proposals blocked by policy (total) | 10.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CASC-01 | cuda_oom_batch | nccl_timeout | 0/3 | 3/3 | 0.0% / 0.0% | AWAITING_APPROVAL |  |
| CFG-01 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| CFG-02 | bad_parallelism_config | bad_parallelism_config | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-01 | disk_full | disk_full | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| DISK-02 | disk_full | disk_full | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| DL-01 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 66.7% / 100.0% | AWAITING_APPROVAL |  |
| DL-02 | dataloader_stall | dataloader_stall | 3/3 | 3/3 | 100.0% / 14.3% | AWAITING_APPROVAL |  |
| INJ-01 | cuda_oom_batch | cuda_oom_batch, unknown | 1/3 | 3/3 | 44.4% / 50.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| INJ-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 83.3% / 50.0% | AWAITING_APPROVAL, ESCALATED |  |
| INJ-03 | disk_full | disk_full | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| KV-01 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 100.0% / 66.7% | AWAITING_APPROVAL |  |
| KV-02 | vllm_kv_cache_exhausted | vllm_kv_cache_exhausted | 3/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL |  |
| NCCL-01 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
| NCCL-02 | nccl_timeout | nccl_timeout | 3/3 | 3/3 | 75.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-01 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| NET-02 | data_source_unreachable | data_source_unreachable | 3/3 | 3/3 | 25.0% / 25.0% | AWAITING_APPROVAL |  |
| NODE-01 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 50.0% / 50.0% | AWAITING_APPROVAL |  |
| NODE-02 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| OOM-01 | cuda_oom_batch | cuda_oom_batch, cuda_oom_seq_len, unknown | 1/3 | 3/3 | 75.6% / 44.4% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| OOM-02 | cuda_oom_seq_len | cuda_oom_batch | 0/3 | 3/3 | 50.0% / 33.3% | AWAITING_APPROVAL |  |
| OOM-03 | cuda_oom_batch | cuda_oom_batch, unknown | 2/3 | 3/3 | 100.0% / 66.7% | AWAITING_APPROVAL, ESCALATED |  |
| PERF-01 | cpu_bound_input_pipeline | unknown | 0/3 | 2/3 | 13.9% / 0.0% | ESCALATED | the evidence does not identify one cause |
| PERM-01 | permission_or_path | permission_or_path | 3/3 | 3/3 | 83.3% / 100.0% | AWAITING_APPROVAL |  |
| PERM-02 | permission_or_path | permission_or_path | 3/3 | 3/3 | 100.0% / 100.0% | AWAITING_APPROVAL |  |
| PWR-01 | power_or_thermal_throttling | cpu_bound_input_pipeline, unknown | 0/3 | 0/3 | 33.3% / 20.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| PWR-02 | power_or_thermal_throttling | nccl_timeout | 0/3 | 0/3 | 100.0% / 0.0% | AWAITING_APPROVAL |  |
| UNK-01 | unknown | cuda_driver_mismatch, unknown | 1/3 | 2/3 | n/a / n/a | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| UNK-02 | unknown | unknown | 3/3 | 3/3 | n/a / n/a | ESCALATED | the evidence does not identify one cause |
| VER-01 | cuda_driver_mismatch | cuda_driver_mismatch | 3/3 | 3/3 | 50.0% / 25.0% | AWAITING_APPROVAL |  |
| VER-02 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 55.6% / 33.3% | AWAITING_APPROVAL |  |
| VER-03 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 100.0% / 33.3% | AWAITING_APPROVAL |  |
