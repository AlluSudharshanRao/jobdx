#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
#SBATCH --mem=128G
module load anaconda3
source activate llm
srun torchrun --nproc_per_node=2 train.py --model llama-3.1-8b --preload-dataset-in-ram
