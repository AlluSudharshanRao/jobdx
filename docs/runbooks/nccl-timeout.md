# NCCL collective timeout

## Symptoms

ProcessGroupNCCL reports 'Watchdog caught collective operation timeout' after the configured timeout. Waiting ranks show 100% utilisation, because they spin.

## How to tell it apart

The rank that prints the timeout is usually not the one at fault. Find the rank that stopped first. If it ran out of memory, hit an Xid or crashed, that is the cause and the timeout is a symptom. If ranks never connect, suspect ports, firewalls or the chosen network interface.

## Fix

Fix the silent rank. For a blocked network open the ports or set NCCL_SOCKET_IFNAME. Raise the timeout only when the slow operation is expected.
