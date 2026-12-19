#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:4
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
#SBATCH --nodes=2
module load anaconda3
source activate llm
srun torchrun --nnodes=2 --nproc_per_node=4 pretrain.py
