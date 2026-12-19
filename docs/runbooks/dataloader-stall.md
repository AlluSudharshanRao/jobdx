# Data loader stall or crash

## Symptoms

'DataLoader timed out', 'DataLoader worker exited unexpectedly', 'Bus error', or utilisation that falls to zero while the job still runs.

## How to tell it apart

A bus error or 'insufficient shared memory' points to a small /dev/shm. High iowait points to a slow mount. If nothing hangs and the CPU is saturated, it is a CPU-bound input pipeline instead.

## Fix

Enlarge shared memory, use fewer workers, or copy data to local disk.
