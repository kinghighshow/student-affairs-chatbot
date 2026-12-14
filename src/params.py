"""Reads params.yaml, the single source of the training hyperparameters that
DVC tracks (owner: Sultan)."""
from functools import lru_cache
from pathlib import Path

import yaml

PARAMS_PATH = Path(__file__).resolve().parents[1] / "params.yaml"


@lru_cache(maxsize=1)
def load_params():
    with PARAMS_PATH.open(encoding="utf-8") as f:
        return yaml.safe_load(f)
