# GPU hardware fault

## Symptoms

Xid events, 'GPU has fallen off the bus', or 'uncorrectable ECC error'. Other ranks then report NCCL timeouts.

## How to tell it apart

Xid 79 means the GPU is gone, Xid 48, 94 and 95 are ECC errors. Xid 13 and 31 are often caused by application bugs, so check the code first for those.

## Fix

Move the job to another node, take the node out of service and open a hardware ticket.
