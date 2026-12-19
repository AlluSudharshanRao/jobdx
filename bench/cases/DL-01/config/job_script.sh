#!/bin/bash
#SBATCH --job-name=train
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --time=12:00:00
module load anaconda3
source activate llm
srun python train.py --data /mnt/nfs-archive/imagenet --workers 8
