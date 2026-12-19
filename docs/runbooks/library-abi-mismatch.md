# Library ABI mismatch

## Symptoms

'undefined symbol' when importing an extension, 'numpy.dtype size changed, may indicate binary incompatibility', or 'compiled using NumPy 1.x'.

## How to tell it apart

The failure is at import, and the named library was built against a different version of PyTorch or NumPy than the one installed. The driver is not involved.

## Fix

Install wheels built for the installed PyTorch and CUDA, or pin NumPy to the major version the library was built with.
