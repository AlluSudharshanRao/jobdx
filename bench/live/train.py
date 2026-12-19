"""A deliberately small training job. Each FAIL mode hits a real operating-system or library error."""

import os
import sys
import time


def log(message: str) -> None:
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} INFO train: {message}", flush=True)


def build() -> tuple:
    import torch

    torch.manual_seed(0)
    model = torch.nn.Sequential(torch.nn.Linear(512, 2048), torch.nn.ReLU(), torch.nn.Linear(2048, 512))
    return torch, model, torch.optim.AdamW(model.parameters(), lr=1e-3)


def train_steps(torch, model, optimizer, steps: int, on_step) -> None:
    for step in range(1, steps + 1):
        x = torch.randn(32, 512)
        loss = (model(x) - x).pow(2).mean()
        loss.backward()
        optimizer.step()
        optimizer.zero_grad()
        log(f"step={step} loss={loss.item():.4f}")
        on_step(step)


def checkpointing(output_dir: str) -> None:
    torch, model, optimizer = build()
    log(f"torch {torch.__version__}, output_dir={output_dir}")

    def save(step: int) -> None:
        os.makedirs(output_dir, exist_ok=True)
        path = f"{output_dir}/step_{step}.pt"
        torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict()}, path)
        log(f"saved {path}")

    train_steps(torch, model, optimizer, 12, save)


def shared_memory() -> None:
    import torch
    from torch.utils.data import DataLoader, Dataset

    class Images(Dataset):
        def __len__(self) -> int:
            return 2048

        def __getitem__(self, i: int):
            return torch.zeros(3, 512, 512)

    workers = int(os.environ.get("NUM_WORKERS", "4"))
    log(f"torch {torch.__version__}, num_workers={workers}, batch_size=32")
    for step, batch in enumerate(DataLoader(Images(), batch_size=32, num_workers=workers), start=1):
        log(f"step={step} batch={tuple(batch.shape)}")


def download() -> None:
    import requests

    url = os.environ["DATASET_URL"]
    log(f"downloading {url}")
    requests.get(url, timeout=10)


def tokenise() -> None:
    log("loading tokenised dataset index")
    import pandas

    log(f"pandas {pandas.__version__}")


MODES = {
    "disk": lambda: checkpointing("/scratch/ckpt"),
    "perm": lambda: checkpointing("/checkpoints/run1"),
    "shm": shared_memory,
    "net": download,
    "abi": tokenise,
}
MODES[sys.argv[1]]()
