#!/bin/bash
docker run --shm-size 64m train-image python train.py   # num_workers=4 batch_size=32
