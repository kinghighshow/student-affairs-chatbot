"""Tests for the model freeze check (owner: Sultan). Runs without trained models."""
import copy

from src.check_models import FROZEN, check_manifest
from src.inference import ENCODER_REVISION
from src.training_utils import data_hash


def frozen_manifest():
    return {model: {"trained_at": "2026-12-14T00:00:00+00:00",
                    "encoder": {"name": "distilbert-base-uncased", "revision": ENCODER_REVISION},
                    "data_sha256": dict(ref["data_sha256"]), "metrics": dict(ref["metrics"]),
                    "versions": {"torch": "x", "transformers": "y"}}
            for model, ref in FROZEN.items()}


def test_committed_data_matches_the_freeze():
    assert check_manifest(frozen_manifest()) == []


def test_flags_missing_model_drifted_metric_and_other_revision():
    manifest = frozen_manifest()
    del manifest["distress"]
    manifest["intent"]["metrics"]["accuracy"] -= 0.1
    manifest["intent"]["encoder"]["revision"] = "other"
    problems = " ".join(check_manifest(copy.deepcopy(manifest)))
    assert "distress: no manifest entry" in problems
    assert "accuracy" in problems and "revision" in problems


def test_data_hash_ignores_line_endings(tmp_path):
    unix, windows = tmp_path / "a.csv", tmp_path / "b.csv"
    unix.write_bytes(b"text,label\nhi,0\n")
    windows.write_bytes(b"text,label\r\nhi,0\r\n")
    assert data_hash(unix) == data_hash(windows)
