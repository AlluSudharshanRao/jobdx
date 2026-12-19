# CPU-bound input pipeline

## Symptoms

GPU utilisation is low and uneven, host CPU is near 100% and nothing fails. Profiler data_time exceeds compute_time.

## How to tell it apart

Nothing hangs or crashes, which separates it from a data loader stall. Clocks are normal, which separates it from throttling.

## Fix

Request more CPUs, use more workers, or do preprocessing ahead of time or on the GPU.
