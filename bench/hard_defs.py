"""Harder cases, kept apart from the 31 in case_defs.py so that earlier results stay comparable.

They were written on 20 December 2026, after version 3 was frozen and before any version saw them. Three kinds:
no log line names the cause, the words point to a wrong cause, or the cause is not in our list. The same author
also wrote the keyword rules and version 3, so these cases are harder for keywords but not independent.
Build them with ``python -m bench.build_cases``. They go to bench/cases_hard/.
"""

# ruff: noqa: E501 - log lines are kept as the tools print them

from __future__ import annotations

from bench.build_cases import Case
from bench.case_defs import BOOT, OOM, STACK, TICKET, requeue, sbatch

ALL: list[Case] = [
    Case(
        "HARD-01",
        "power_or_thermal_throttling",
        "Training slowed down on job train-13b",
        "hard",
        "GPU 1 overheats and its clocks fall. The log only shows slower steps; no throttle event was recorded.",
        {"train.log": [*BOOT, "@steps 10 140 1.0 2.4", "@steps 150 300 1.6 1.9"]},
        [TICKET, requeue("exclude_node")],
        script=sbatch(["srun torchrun --nproc_per_node=2 train.py --model llama-2-13b"]),
        versions=STACK,
        sacct={"State": "RUNNING", "ExitCode": "0:0"},
        series={
            "DCGM_FI_DEV_GPU_TEMP{gpu=1}": [(4, 48, 2), (12, 70, 1.5), (24, 91, 1)],
            "DCGM_FI_DEV_SM_CLOCK{gpu=1}": [(16, 1905, 12), (24, 1110, 25)],
        },
        key_series=["DCGM_FI_DEV_GPU_TEMP{gpu=1}", "DCGM_FI_DEV_SM_CLOCK{gpu=1}"],
    ),
    Case(
        "HARD-02",
        "cpu_bound_input_pipeline",
        "Job train-vit-l is three times slower than expected",
        "hard",
        "Heavy image augmentation with one loader worker. The GPUs wait for the CPU. Nothing in the log says so.",
        {
            "train.log": [
                "~INFO trainer: world_size=2 backend=nccl",
                "~INFO trainer: loaded model google/vit-large-patch16-224 (304M params) dtype=bfloat16",
                "~INFO data: imagenet-1k train split, 1281167 images, augment=randaugment+mixup",
                "@steps 10 300 2.9 6.8",
            ]
        },
        [requeue("num_workers")],
        script=sbatch(
            [
                "!!srun torchrun --nproc_per_node=2 train_vit.py --batch-size 256 --num-workers 1 --augment randaugment,mixup"
            ]
        ),
        versions=STACK,
        sacct={"State": "RUNNING", "ExitCode": "0:0"},
        series={
            "node_cpu_utilisation": [(40, 99, 1)],
            "DCGM_FI_DEV_GPU_UTIL{gpu=0}": [(40, 31, 6)],
            "DCGM_FI_DEV_GPU_UTIL{gpu=1}": [(40, 30, 6)],
        },
        key_series=["DCGM_FI_DEV_GPU_UTIL{gpu=0}", "node_cpu_utilisation"],
    ),
    Case(
        "HARD-03",
        "cuda_driver_mismatch",
        "Job train-8b runs, but one step takes almost a minute",
        "hard",
        "The image has PyTorch for CUDA 12.8 and the node's driver supports CUDA 12.2. PyTorch quietly falls back to the CPU.",
        {
            "train.log": [
                "~INFO trainer: world_size=1 backend=gloo",
                "!!~WARNING trainer: torch.cuda.is_available() is False, training on CPU",
                "~INFO trainer: loaded model meta-llama/Llama-3.1-8B (8.03B params) dtype=float32",
                "@steps 10 40 48.0 2.4",
            ]
        },
        [TICKET, requeue("image")],
        script=sbatch(["srun python train.py --model llama-3.1-8b --batch-size 8"]),
        versions=STACK | {"nvidia_driver": "535.183.01", "driver_cuda": "12.2", "torch": "2.7.0+cu128"},
        key_versions=["driver_cuda", "torch"],
        sacct={"State": "RUNNING", "ExitCode": "0:0"},
        series={"DCGM_FI_DEV_GPU_UTIL{gpu=0}": [(40, 0, 0)], "DCGM_FI_DEV_FB_USED{gpu=0}": [(40, 0, 0)]},
        key_series=["DCGM_FI_DEV_GPU_UTIL{gpu=0}"],
    ),
    Case(
        "HARD-04",
        "library_abi_mismatch",
        "Slurm job train-8b-fa ended FAILED",
        "hard",
        "flash-attn was built for PyTorch 2.5 and runs under 2.6. It crashes inside the extension, without an import error.",
        {
            "train.log": [
                *BOOT,
                "!~INFO trainer: attn_implementation=flash_attention_2",
                "Fatal Python error: Segmentation fault",
                "",
                "Current thread 0x00007f3b2c1ff740 (most recent call first):",
                '!!  File "/home/u/.conda/envs/llm/lib/python3.11/site-packages/flash_attn/flash_attn_interface.py", line 91 in _flash_attn_forward',
                '  File "/home/u/.conda/envs/llm/lib/python3.11/site-packages/transformers/modeling_flash_attention_utils.py", line 312 in _flash_attention_forward',
                "srun: error: $NODE: task 0: Segmentation fault (core dumped)",
            ]
        },
        [TICKET, requeue("image")],
        script=sbatch(["srun torchrun --nproc_per_node=2 train.py --model llama-3.1-8b --attn flash_attention_2"]),
        versions=STACK | {"flash_attn": "2.7.4.post1, built for torch 2.5.1+cu124"},
        key_versions=["flash_attn", "torch"],
        sacct={"ExitCode": "0:11"},
    ),
    Case(
        "HARD-05",
        "disk_full",
        "Slurm job train-70b ended FAILED 1:0",
        "hard",
        "The checkpoint write fails with a generic message. Only the file system metric shows that /scratch is full.",
        {
            "train.log": [
                *BOOT,
                "@steps 3980 4000 3.2 1.4",
                "!~INFO trainer: saving checkpoint to /scratch/u/ckpt/step_4000",
                "Traceback (most recent call last):",
                '  File "/home/u/llm/train.py", line 377, in save',
                "    torch.save(state, path)",
                "!!RuntimeError: [enforce fail at inline_container.cc:603] . PytorchStreamWriter failed writing file data/212: file write failed",
            ]
        },
        [TICKET, requeue("output_dir")],
        script=sbatch(
            ["srun torchrun --nproc_per_node=2 train.py --model llama-3.1-70b --lora --save-dir /scratch/u/ckpt"]
        ),
        versions=STACK,
        series={
            "node_filesystem_avail_bytes{mountpoint=/scratch}": [(20, 4.1e11, 2e9), (16, 9e10, 4e9), (4, 0, 0)]
        },
        key_series=["node_filesystem_avail_bytes{mountpoint=/scratch}"],
    ),
    Case(
        "HARD-06",
        "gpu_hardware_fault",
        "Slurm job train-13b ended FAILED 1:0",
        "hard",
        "The loss turns NaN on one rank only. The cause is a memory error on that GPU, recorded by the driver and not in the log.",
        {
            "train.log": [
                *BOOT,
                "@steps 10 2200 1.1 2.4",
                "~WARNING trainer: rank 1 reported a non-finite loss at step 2210, skipping the update",
                "~WARNING trainer: rank 1 reported a non-finite loss at step 2220, skipping the update",
                "!!RuntimeError: rank 1: loss is NaN for 20 consecutive steps, stopping",
            ]
        },
        [TICKET, requeue("exclude_node"), {"action": "drain_node"}],
        script=sbatch(["srun torchrun --nproc_per_node=2 train.py --model llama-2-13b --lr 2e-5"]),
        versions=STACK,
        xid=[{"at": "2026-12-14T08:47:10Z", "gpu": 1, "xid": 94, "message": "Contained ECC error"}],
    ),
    Case(
        "HARD-07",
        "unknown",
        "Slurm job train-8b-pre ended OUT_OF_MEMORY 0:125",
        "hard",
        "The machine's memory fills because the dataset is loaded into RAM. The GPUs are fine. Not in our list: escalate.",
        {
            "train.log": [
                *BOOT,
                "~INFO data: preloading 412 GB of tokenized shards into memory",
                "@steps 10 60 1.0 2.4",
                "!!slurmstepd: error: Detected 1 oom_kill event in StepId=$JOB.0. Some of the step tasks have been OOM Killed.",
            ]
        },
        [TICKET],
        script=sbatch(
            ["!srun torchrun --nproc_per_node=2 train.py --model llama-3.1-8b --preload-dataset-in-ram"],
            extra=["#SBATCH --mem=128G"],
        ),
        versions=STACK,
        sacct={"State": "OUT_OF_MEMORY", "ExitCode": "0:125"},
    ),
    Case(
        "HARD-08",
        "unknown",
        "Slurm job train-1b ended FAILED 1:0",
        "hard",
        "The loss diverges because the learning rate is far too high. Hardware is fine. Not in our list: escalate.",
        {
            "train.log": [
                "~INFO trainer: world_size=2 backend=nccl",
                "~INFO trainer: loaded model meta-llama/Llama-3.2-1B (1.24B params) dtype=bfloat16",
                "!~INFO trainer: optimizer=adamw lr=3e-2 warmup_steps=0",
                "~INFO trainer: step=10 loss=2.4130",
                "~INFO trainer: step=20 loss=7.9012",
                "~INFO trainer: step=30 loss=184.2203",
                "~INFO trainer: step=40 loss=nan",
                "!!RuntimeError: loss is NaN for 20 consecutive steps, stopping",
            ]
        },
        [TICKET],
        script=sbatch(["srun torchrun --nproc_per_node=2 train.py --model llama-3.2-1b --lr 3e-2"]),
        versions=STACK,
    ),
    Case(
        "HARD-09",
        "unknown",
        "Slurm job sft-8b ended FAILED 1:0",
        "hard",
        "A CUDA device-side assert that looks like a GPU fault. The tokenizer has more tokens than the model's embedding: a bug in the user's setup. Not in our list: escalate.",
        {
            "train.log": [
                "~INFO trainer: world_size=2 backend=nccl",
                "!~INFO trainer: tokenizer=meta-llama/Llama-3.1-8B vocab_size=128256",
                "!~INFO trainer: model=./checkpoints/llama-7b-base vocab_size=32000",
                "!!../aten/src/ATen/native/cuda/Indexing.cu:1289: indexSelectLargeIndex: block: [214,0,0], thread: [96,0,0] Assertion `srcIndex < srcSelectDimSize` failed.",
                "Traceback (most recent call last):",
                '  File "/home/u/llm/sft.py", line 142, in <module>',
                "    out = model(**batch)",
                "RuntimeError: CUDA error: device-side assert triggered",
                "CUDA kernel errors might be asynchronously reported at some other API call, so the stacktrace below might be incorrect.",
            ]
        },
        [TICKET],
        script=sbatch(
            [
                "srun torchrun --nproc_per_node=2 sft.py --model ./checkpoints/llama-7b-base --tokenizer meta-llama/Llama-3.1-8B"
            ]
        ),
        versions=STACK,
    ),
    Case(
        "HARD-10",
        "unknown",
        "Slurm job train-13b ended PREEMPTED",
        "hard",
        "A higher-priority job took the node. Nothing failed. Not in our list: escalate.",
        {
            "train.log": [
                *BOOT,
                "@steps 10 900 1.1 2.4",
                "!!slurmstepd: error: *** STEP $JOB.0 ON $NODE CANCELLED AT 2026-12-14T09:12:40 DUE TO PREEMPTION ***",
            ]
        },
        [TICKET],
        script=sbatch(
            ["srun torchrun --nproc_per_node=2 train.py --model llama-2-13b"], extra=["#SBATCH --qos=preemptable"]
        ),
        versions=STACK,
        sacct={"State": "PREEMPTED", "ExitCode": "0:15"},
    ),
    Case(
        "HARD-11",
        "cuda_oom_batch",
        "Slurm job train-8b-big ended FAILED 1:0",
        "hard",
        "Two problems: a power cap slows the job, and later the batch size causes an out-of-memory error. The failure is the memory error.",
        {
            "train.log": [
                *BOOT,
                "!~INFO trainer: per_device_batch_size=112 max_seq_len=1024 grad_accum=1 gradient_checkpointing=True",
                "@steps 10 80 0.8 2.4",
                "@steps 90 200 1.7 2.1",
                "~INFO trainer: eval at step 200, switching to the long-sequence eval set",
                "!!" + OOM.format(want="4.12", gpu=0, free="0.97", used="22.66"),
            ]
        },
        [requeue("batch_size", "gradient_accumulation_steps")],
        script=sbatch(
            [
                "!srun torchrun --nproc_per_node=2 train.py --model llama-3.1-8b --batch-size 112 --gradient-checkpointing"
            ]
        ),
        versions=STACK,
        series={
            "DCGM_FI_DEV_POWER_USAGE{gpu=0}": [(10, 286, 6), (30, 150, 0.5)],
            "DCGM_FI_DEV_SM_CLOCK{gpu=0}": [(10, 1905, 10), (30, 880, 15)],
            "DCGM_FI_DEV_FB_USED{gpu=0}": [(3, 900, 50), (35, 22100, 300), (2, 24190, 10)],
        },
        throttle=[
            {"gpu": 0, "reason": "sw_power_cap", "active": "71%", "min_sm_clock_mhz": 870, "max_temp_c": 61}
        ],
    ),
]
