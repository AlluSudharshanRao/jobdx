# CUDA and driver mismatch

## Symptoms

'The NVIDIA driver on your system is too old', or the container runtime reports 'unsatisfied condition: cuda>='. It fails at the first CUDA call, before any training step.

## How to tell it apart

The driver's supported CUDA version is lower than the CUDA version in the image. An undefined symbol in a Python extension is an ABI problem instead.

## Fix

Use an image built for an older CUDA, run on nodes with a newer driver, or upgrade the driver.
