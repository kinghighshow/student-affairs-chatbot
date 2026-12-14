"""Shared training helpers for the two PyTorch heads: seeds, the training loop
and the model manifest that freezes how each model was built (owner: Sultan)."""
import hashlib
import json
import platform
import random
from datetime import datetime, timezone
from importlib.metadata import version

import numpy as np
import torch

from src.inference import ENCODER_NAME, ENCODER_REVISION, MANIFEST_PATH, MODEL_DIR

SEED = 42


def set_seed(seed=SEED):
    """Seed every random source and ask PyTorch for deterministic kernels, so the
    same data, code and library versions give the same model."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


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


def data_hash(path):
    """SHA-256 of a data file, ignoring Windows/Unix line endings so the same
    CSV checked out on any laptop gives the same hash."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def write_manifest(model, data_files, metrics, settings):
    """Record one model's build in model/manifest.json (merged with the other
    model's entry). check_models.py compares it with the frozen reference."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}
    manifest[model] = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": SEED,
        "encoder": {"name": ENCODER_NAME, "revision": ENCODER_REVISION},
        "data_sha256": {p.name: data_hash(p) for p in data_files},
        "settings": settings,
        "metrics": metrics,
        "versions": {"python": platform.python_version(),
                     **{pkg: version(pkg) for pkg in ("torch", "transformers", "scikit-learn", "numpy")}},
    }
    MODEL_DIR.mkdir(exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
