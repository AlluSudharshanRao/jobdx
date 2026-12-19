# Wrong path or missing permission

## Symptoms

'No such file or directory' or 'Permission denied' on the first read or write.

## How to tell it apart

A failing write after many good ones is more likely a full disk. A failing remote URL is a network problem.

## Fix

Correct the path or the mount, or choose an output folder the job's user owns.
