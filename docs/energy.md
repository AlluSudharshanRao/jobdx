# How GPU energy is measured

## Method

1. The node agent on the serving node reads NVML's cumulative counter, `nvmlDeviceGetTotalEnergyConsumption`, in
   millijoules since the driver loaded. If `CUDA_VISIBLE_DEVICES` is set, as in a Slurm job, it reads only those GPUs.
2. The gateway reads it when a model request starts and when it ends.
3. Time is cut into intervals at every start and end of any request. Each interval's energy is divided
   among the requests active in it, in proportion to their token rate (generated tokens per second).
4. An incident's energy is the sum over its requests, calculated when the incident ends.

GPU time, and so the cost of a self-served model, is attributed in the same way.

**Example.** Two requests overlap for one second while the GPU uses 100 J. One generates 300 tokens, the other
100. They are charged 75 J and 25 J.

Code: `src/clustermedic/observability/energy.py`. A property test checks that the shares always add up to the
energy used while the GPU was busy.

## Why not average power

NVML's power reading is an average over time. A short request would be charged for its neighbours before and
after it. The difference of a cumulative counter has no such smearing.

## Check on real hardware

On an RTX 5060 Laptop GPU (driver 610.71), 19 December 2026:

- The counter exists and changes about every 100 ms.
- Three overlapping requests were charged 5.37, 3.03 and 1.35 J. The sum, 9.75 J, equals the counter's change.
- One read through the node agent took 8.8 ms (median of 30).

The GPU was idle in that check, so the joules say nothing about a model. They show that the attribution loses
and invents nothing.

## Check under a real load

Run `20261220-023508-vllm-e2f36c`, Qwen2.5-14B on an L40S, 93 incidents, four at a time, 98% GPU utilisation:

- The shares of the 93 incidents add up to 398.0 kJ.
- A separate program read the GPU's power every 5 s. Its mean, 313 W, times the 1,283 s of the run gives 402 kJ.

So the attribution agrees with an independent measurement to about 1%. The samples began five minutes after the
run did, and are in `reports/gpu/gpu-samples-27247487.csv`.

## Limits

- **Resolution.** With a step of about 100 ms, the energy of one very short call is uncertain. Incidents last
  much longer, so their totals are reliable.
- **Idle power is included** while a request is active. It is real, but at low load it makes each request look
  more expensive.
- **Reading the prompt is undercounted.** Shares use generated tokens. A request with a long prompt and a short
  answer is charged too little when it overlaps others.
- **Prefix caching** is not credited to the request that benefits.
- **A request still running** when its neighbour's share is read is assumed to be average.
- Only the GPU is measured: no CPU, memory, network or cooling.
- If any read fails, the result is "not measured". It is never reported as zero.
- The GPU must not run anyone else's work during a measurement.
