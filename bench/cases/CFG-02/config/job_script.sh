#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:8
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
module load anaconda3
source activate llm
srun vllm serve Qwen/Qwen2.5-7B-Instruct --tensor-parallel-size 8
