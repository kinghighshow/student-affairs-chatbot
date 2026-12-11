"""Shared training loop for the two PyTorch heads (owner: Sultan)."""
import random

import numpy as np
import torch

SEED = 42


def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def train_head(head, x, y, loss_fn, epochs=300, lr=1e-3, weight_decay=1e-4):
    """Full-batch Adam training. The datasets are a few hundred rows, so one
    batch per epoch is fast and stable."""
    opt = torch.optim.Adam(head.parameters(), lr=lr, weight_decay=weight_decay)
    head.train()
    for _ in range(epochs):
        opt.zero_grad()
        loss = loss_fn(head(x), y)
        loss.backward()
        opt.step()
    head.eval()
    return loss.item()
