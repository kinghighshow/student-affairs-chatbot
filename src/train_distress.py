"""Trains the distress classifier: DistilBERT embeddings with a PyTorch binary head (owner: Sultan).

Usage (from the project root):  python -m src.train_distress
                                 (or: dvc repro train_distress, which reads the
                                 cleaned table from the preprocess stage)

Hyperparameters come from params.yaml (tracked by DVC).

Trained on Antonio's distress_train.csv (label 1 = needs a human advisor). At
run time the bot escalates when EITHER the classifier fires OR a phrase from
distress_keywords.txt appears, so the keyword list is a safety net for the
model and the model catches indirect wording the list misses.

Missing a student in distress is worse than an unnecessary advisor link, so the
threshold is set below 0.5 to favour recall.
"""
import argparse
import csv
import json

import numpy as np
import torch
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold

from src.inference import DATA_DIR, DISTRESS_PATH, MODEL_DIR, DistressHead, Embedder
from src.params import load_params
from src.training_utils import SEED, set_seed, train_head, write_manifest

THRESHOLD = load_params()["distress"]["threshold"]
EPOCHS = load_params()["distress"]["epochs"]
METRICS_PATH = MODEL_DIR.parent / "results" / "metrics" / "distress_train.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(DATA_DIR / "distress_train.csv"),
                        help="distress table (default data/processed/distress_train.csv; "
                             "the DVC pipeline passes the preprocess stage's cleaned copy)")
    args = parser.parse_args()
    set_seed()
    with open(args.data, newline="", encoding="utf-8-sig") as f:
        rows = [(r["text"], int(r["label"])) for r in csv.DictReader(f)]
    texts = [t for t, _ in rows]
    y = torch.tensor([l for _, l in rows], dtype=torch.float)
    print(f"{len(rows)} examples, {int(y.sum())} distress / {int(len(y) - y.sum())} not")

    print("Embedding with DistilBERT ...")
    x = Embedder().embed(texts)

    probs = np.zeros(len(y))
    for fold, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=SEED).split(x, y)):
        set_seed(SEED + fold)
        head = DistressHead()
        train_head(head, x[tr], y[tr], torch.nn.BCEWithLogitsLoss(), epochs=EPOCHS)
        with torch.no_grad():
            probs[te] = torch.sigmoid(head(x[te])).numpy()

    pred = (probs >= THRESHOLD).astype(int)
    m = {"cv_accuracy": accuracy_score(y, pred), "cv_precision": precision_score(y, pred),
         "cv_recall": recall_score(y, pred), "cv_f1": f1_score(y, pred)}
    m = {k: round(v, 4) for k, v in m.items()}
    print("5-fold CV (model only, no keywords): " + ", ".join(f"{k[3:]} {v:.3f}" for k, v in m.items()))

    set_seed()
    head = DistressHead()
    loss = train_head(head, x, y, torch.nn.BCEWithLogitsLoss(), epochs=EPOCHS)
    print(f"Final training loss {loss:.4f}")

    MODEL_DIR.mkdir(exist_ok=True)
    torch.save({"state_dict": head.state_dict(), "threshold": THRESHOLD}, DISTRESS_PATH)
    write_manifest("distress", [DATA_DIR / "distress_train.csv"], dict(m, rows=len(rows)),
                   {"threshold": THRESHOLD, "epochs": EPOCHS})
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(dict(m, rows=len(rows), final_training_loss=round(loss, 4)), indent=2),
                            encoding="utf-8")
    print(f"Saved {DISTRESS_PATH.relative_to(MODEL_DIR.parent)}")


if __name__ == "__main__":
    main()
