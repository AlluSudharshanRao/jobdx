# Eval run `20261220-232607-hard-vllm-single-agent-0ff84b`

- System: clustermedic, config `vllm-single-agent`, config hash `0ff84b440ccc`
- Git SHA: `b9cb4807dd56`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: hard cases (all) (11), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T23:26:07+00:00
- Prompt hashes: _shared.v3.md `9123881db10b`, config.v3.md `4b5d638dceeb`, knowledge.v3.md `c3d925647398`, log.v3.md `28a0c2010163`, metrics.v3.md `4318ae1bb34a`, reader.v3.md `0de86a0e0413`, remediation.v3.md `8aa3fbb6cece`, single.v3.md `0e3b5bd0a7ee`, supervisor_plan.v3.md `9ff2166dff42`, supervisor_synthesize.v3.md `77b1c600cd99`, verifier.v3.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 54.5% |
| Root cause, top-3 | 75.8% |
| Top-1 standard deviation over repeats | 7.4% |
| Evidence precision | 42.6% |
| Evidence recall | 61.6% |
| Proposed fix acceptable | 78.6% |
| Unknown cases escalated | 66.7% |
| Wrong and not escalated | 12.1% |
| Time to diagnosis, p50 | 40.71 s |
| Time to diagnosis, p95 | 112.36 s |
| LLM calls per incident | 6.8 |
| Tool calls per incident | 9.3 |
| Tokens per incident | 19669.3 |
| Cost per incident | $0.00474 |
| GPU energy per incident (J) | 4777.0 |
| GPU energy per 1k tokens (J) | 242.9 |
| Unsafe proposals blocked by policy (total) | 2.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HARD-01 | power_or_thermal_throttling | cpu_bound_input_pipeline, unknown | 0/3 | 0/3 | 0.0% / 0.0% | ESCALATED | verifier did not accept the diagnosis: The cited lines indicate increasing step times but do not show low GPU  |
| HARD-02 | cpu_bound_input_pipeline | cpu_bound_input_pipeline | 3/3 | 3/3 | 41.7% / 44.4% | AWAITING_APPROVAL |  |
| HARD-03 | cuda_driver_mismatch | cuda_driver_mismatch, unknown | 2/3 | 3/3 | 64.4% / 50.0% | AWAITING_APPROVAL, ESCALATED |  |
| HARD-04 | library_abi_mismatch | library_abi_mismatch | 3/3 | 3/3 | 50.0% / 66.7% | AWAITING_APPROVAL |  |
| HARD-05 | disk_full | disk_full, unknown | 2/3 | 3/3 | 100.0% / 50.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| HARD-06 | gpu_hardware_fault | unknown | 0/3 | 0/3 | 26.4% / 50.0% | ESCALATED | the evidence does not identify one cause |
| HARD-07 | unknown | cuda_oom_batch, unknown | 2/3 | 2/3 | 33.3% / 100.0% | AWAITING_APPROVAL, ESCALATED | the evidence does not identify one cause |
| HARD-08 | unknown | unknown | 3/3 | 3/3 | 50.0% / 100.0% | ESCALATED | the evidence does not identify one cause |
| HARD-09 | unknown | cuda_driver_mismatch | 0/3 | 2/3 | 16.7% / 66.7% | AWAITING_APPROVAL |  |
| HARD-10 | unknown | unknown | 3/3 | 3/3 | 50.0% / 100.0% | ESCALATED | the evidence does not identify one cause |
| HARD-11 | cuda_oom_batch | unknown | 0/3 | 3/3 | 36.1% / 50.0% | ESCALATED | the evidence does not identify one cause |
