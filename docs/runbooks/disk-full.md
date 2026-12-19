# Disk full

## Symptoms

'No space left on device' or 'Disk quota exceeded'. PyTorch often hides the reason: torch.save can fail with only 'PytorchStreamWriter failed writing file' and 'unexpected pos', with no mention of space.

## How to tell it apart

Check the free space of the volume being written to, including /tmp and container scratch, and quotas. Several successful checkpoints before the failure are typical. A permission error fails on the first write.

## Fix

Write to a larger volume, keep fewer checkpoints, or set TMPDIR.
