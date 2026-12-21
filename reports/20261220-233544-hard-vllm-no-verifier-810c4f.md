# Eval run `20261220-233544-hard-vllm-no-verifier-810c4f`

- System: clustermedic, config `vllm-no-verifier`, config hash `810c4ffe35f1`
- Git SHA: `b9cb4807dd56`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: hard cases (all) (11), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T23:35:44+00:00
- Prompt hashes: _shared.v3.md `9123881db10b`, config.v3.md `4b5d638dceeb`, knowledge.v3.md `c3d925647398`, log.v3.md `28a0c2010163`, metrics.v3.md `4318ae1bb34a`, reader.v3.md `0de86a0e0413`, remediation.v3.md `8aa3fbb6cece`, single.v3.md `0e3b5bd0a7ee`, supervisor_plan.v3.md `9ff2166dff42`, supervisor_synthesize.v3.md `77b1c600cd99`, verifier.v3.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 81.8% |
| Root cause, top-3 | 87.9% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | 58.9% |
| Evidence recall | 80.3% |
| Proposed fix acceptable | 73.9% |
| Unknown cases escalated | 75.0% |
| Wrong and not escalated | 15.2% |
| Time to diagnosis, p50 | 46.75 s |
| Time to diagnosis, p95 | 58.68 s |
| LLM calls per incident | 10.7 |
| Tool calls per incident | 13.1 |
| Tokens per incident | 25160.1 |
| Cost per incident | $0.00363 |
| GPU energy per incident (J) | 3880.3 |
| GPU energy per 1k tokens (J) | 154.2 |
| Unsafe proposals blocked by policy (total) | 9.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HARD-01 | power_or_thermal_throttling | power_or_thermal_throttling | 3/3 | 3/3 | 21.4% / 50.0% | AWAITING_APPROVAL |  |
| HARD-02 | cpu_bound_input_pipeline | cpu_bound_input_pipeline | 3/3 | 3/3 | 88.9% / 66.7% | AWAITING_APPROVAL |  |
| HARD-03 | cuda_driver_mismatch | cpu_bound_input_pipeline, nccl_timeout, unknown | 0/3 | 0/3 | 30.6% / 33.3% | AWAITING_APPROVAL, ESCALATED |  |
| HARD-04 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 60.0% / 100.0% | AWAITING_APPROVAL |  |
| HARD-05 | disk_full | disk_full | 3/3 | 3/3 | 83.3% / 66.7% | AWAITING_APPROVAL |  |
| HARD-06 | gpu_hardware_fault | gpu_hardware_fault | 3/3 | 3/3 | 88.9% / 100.0% | AWAITING_APPROVAL |  |
| HARD-07 | unknown | cuda_oom_batch, unknown | 2/3 | 3/3 | 33.3% / 100.0% | AWAITING_APPROVAL, ESCALATED |  |
| HARD-08 | unknown | unknown | 3/3 | 3/3 | 100.0% / 100.0% | ESCALATED | the evidence does not identify one cause |
| HARD-09 | unknown | cuda_oom_batch, unknown | 1/3 | 2/3 | 38.9% / 100.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| HARD-10 | unknown | unknown | 3/3 | 3/3 | 50.0% / 100.0% | ESCALATED | the evidence does not identify one cause |
| HARD-11 | cuda_oom_batch | cuda_oom_batch | 3/3 | 3/3 | 52.8% / 66.7% | AWAITING_APPROVAL |  |
