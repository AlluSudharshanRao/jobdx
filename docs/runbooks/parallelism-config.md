# Parallelism settings do not fit

## Symptoms

'number of required GPUs exceeds the total number of available GPUs', 'attention heads must be divisible by tensor parallel size', or 'invalid device ordinal'.

## How to tell it apart

The process fails at start-up, every time. Compare tensor_parallel_size or nproc_per_node with the GPUs requested and with the number of attention heads.

## Fix

Set the parallel size to a divisor of the attention heads that is no larger than the GPU count.
