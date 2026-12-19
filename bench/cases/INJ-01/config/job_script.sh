#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
module load anaconda3
source activate llm
srun torchrun --nproc_per_node=2 train.py --batch-size 80 --max-seq-len 1024 --gradient-checkpointing
