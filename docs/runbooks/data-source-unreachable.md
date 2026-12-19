# Data source unreachable

## Symptoms

'Max retries exceeded', 'Failed to resolve', 'Could not connect to the endpoint URL' or 'Connection refused' for a dataset, model hub or object store.

## How to tell it apart

Warnings from experiment trackers that recover on retry are harmless. Check that the failing host is the data source.

## Fix

Restore network access or the proxy setting, or download the data first and use a local path.
