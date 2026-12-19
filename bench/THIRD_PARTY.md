# Third-party data

| Dataset | Source | Version | Licence | Use |
| --- | --- | --- | --- | --- |
| GPUAlert evaluation corpus | https://github.com/Parv-01/gpualert-eval | commit `f402b79fec11832bfb30aa02a8ca5fc6b4548a41` | MIT, Copyright (c) 2026 Parv (checked 19 December 2026) | External test, `bench/harness/external.py` |

The corpus is downloaded when needed and not copied into this repository. It has 474 labelled logs: 360 from
injected faults, 90 synthetic and 24 collected in the wild.

Everything in `bench/cases/` was made for this project. Cases marked `provenance: live` contain the output of
`bench/live/capture.sh`. The others were written by hand in the message formats of the tools they imitate.
