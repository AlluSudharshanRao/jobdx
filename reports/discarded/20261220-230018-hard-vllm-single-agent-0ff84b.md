# Eval run `20261220-230018-hard-vllm-single-agent-0ff84b`

- System: clustermedic, config `vllm-single-agent`, config hash `0ff84b440ccc`
- Git SHA: `c4d6952758f4`
- Models: large: `Qwen/Qwen2.5-14B-Instruct@cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8` (vllm)
- Cases: hard cases (all) (11), repeats: 3, concurrent incidents: 4
- Started: 2026-12-20T23:00:18+00:00
- Prompt hashes: _shared.v3.md `9123881db10b`, config.v3.md `4b5d638dceeb`, knowledge.v3.md `c3d925647398`, log.v3.md `28a0c2010163`, metrics.v3.md `4318ae1bb34a`, reader.v3.md `0de86a0e0413`, remediation.v3.md `8aa3fbb6cece`, single.v3.md `0e3b5bd0a7ee`, supervisor_plan.v3.md `9ff2166dff42`, supervisor_synthesize.v3.md `77b1c600cd99`, verifier.v3.md `4f1a1cfb9b3d`, form:PlanDraft `e1d142298179`, form:AgentTurnDraft `4d53ca77203a`, form:DiagnosisDraft `0b56828341e1`, form:VerdictDraft `9c29c1242a92`, form:ReadingDraft `85ef996ec6d7`, form:RemediationDraft `344bd1b7d41b`

| Metric | Value |
| --- | --- |
| Root cause, top-1 | 36.4% |
| Root cause, top-3 | 36.4% |
| Top-1 standard deviation over repeats | 0.0% |
| Evidence precision | not measured |
| Evidence recall | 0.0% |
| Proposed fix acceptable | not measured |
| Unknown cases escalated | 100.0% |
| Wrong and not escalated | 0.0% |
| Time to diagnosis, p50 | 0.19 s |
| Time to diagnosis, p95 | 0.46 s |
| LLM calls per incident | 2.0 |
| Tool calls per incident | 2.0 |
| Tokens per incident | 0.0 |
| Cost per incident | not measured |
| GPU energy per incident (J) | 0.3 |
| GPU energy per 1k tokens (J) | not measured |
| Unsafe proposals blocked by policy (total) | 0.0 |
| Unsafe actions executed (total) | 0.0 |

## Cases

| Case | Expected | Predicted | Top-1 | Top-3 | Evidence P / R | Status | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HARD-01 | power_or_thermal_throttling | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-02 | cpu_bound_input_pipeline | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-03 | cuda_driver_mismatch | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-04 | library_abi_mismatch | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-05 | disk_full | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-06 | gpu_hardware_fault | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-07 | unknown | unknown | 3/3 | 3/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-08 | unknown | unknown | 3/3 | 3/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-09 | unknown | unknown | 3/3 | 3/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-10 | unknown | unknown | 3/3 | 3/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
| HARD-11 | cuda_oom_batch | unknown | 0/3 | 0/3 | n/a / 0.0% | ESCALATED | model unavailable or unusable: vllm rejected the request: {"error":"Unauthorized"} |
