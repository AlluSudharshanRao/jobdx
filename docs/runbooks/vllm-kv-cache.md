# vLLM KV cache exhausted

## Symptoms

Latency rises while GPUs stay busy. vLLM logs 'preempted ... not enough KV cache space', cache usage sits near 100% and requests wait. At start-up the same shortage appears as 'No available memory for the cache blocks'.

## How to tell it apart

This is not a CUDA out-of-memory crash: vLLM reserves memory up front and the server keeps running, or refuses to start. Compare cuda blocks with max_model_len and max_num_seqs.

## Fix

Raise gpu_memory_utilization, lower max_num_seqs or max_model_len, or add GPUs with tensor_parallel_size.
