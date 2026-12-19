# CUDA out of memory

## Symptoms

A training or inference process raises torch.OutOfMemoryError. DCGM_FI_DEV_FB_USED climbs to the card's capacity and then drops to zero.

## How to tell it apart

Batch size: the failure comes in the first steps, the batch size is large for the card, and sequence length is ordinary. Sequence length: batch size is already small, the sequence length is long or gradient checkpointing is off, and the failure may wait until the longest sample arrives. An evaluation loop can have its own, larger batch size.

## Fix

Lower the per-device batch size and raise gradient accumulation to keep the effective batch. For long sequences enable gradient checkpointing or shorten max_seq_len.
