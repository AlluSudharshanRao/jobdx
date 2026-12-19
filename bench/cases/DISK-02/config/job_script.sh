#!/bin/bash
mount -t tmpfs -o size=64m tmpfs /scratch
python train.py   # output_dir=/scratch/ckpt, saves every step
