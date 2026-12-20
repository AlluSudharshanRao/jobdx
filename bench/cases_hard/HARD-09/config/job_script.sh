#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
module load anaconda3
source activate llm
srun torchrun --nproc_per_node=2 sft.py --model ./checkpoints/llama-7b-base --tokenizer meta-llama/Llama-3.1-8B
