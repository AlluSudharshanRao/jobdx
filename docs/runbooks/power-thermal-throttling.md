# Power or thermal throttling

## Symptoms

Step time rises with no error. SM clock falls while utilisation stays high.

## How to tell it apart

sw_power_cap with power flat at a round number means a power limit. hw_thermal_slowdown or sw_thermal_slowdown with temperature near 90 C means cooling. One slow GPU slows every rank of a synchronous job.

## Fix

Restore the power limit, or move the job off the node and have its cooling checked.
