"""Trains the intent classifier: DistilBERT fine-tuned with a PyTorch classification head (owner: Sultan).

Usage (from the project root):
    python -m src.train_intent          # hold-out check, then train the final model (~2 min on CPU)
    python -m src.train_intent --cv     # 5-fold cross-validation instead of one hold-out (~5 min)

Each class represents a supported FAQ identifier or the reserved
OUT_OF_SCOPE target. The chatbot retrieves supported answers by
faq_id and returns a fallback response for unsupported predictions.
The textual intent name is looked up from faq_kb.csv.

Why fine-tune: a head on frozen DistilBERT embeddings reached about 0.69
cross-validated accuracy. Letting DistilBERT's weights adapt to our 25 classes
(small learning rate, a few epochs) raised it to about 0.80.

Steps:
1. Load John's paraphrases (intent_train.csv) plus each FAQ's own question.
2. Measure accuracy on unseen sentences (20% hold-out, or 5-fold with --cv).
3. Retrain on all rows; save model/intent_encoder/ and model/intent_head.pt,
   and record seed, versions, data hashes and metrics in model/manifest.json.
"""
import argparse
import csv

import numpy as np
import torch
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, train_test_split

from src.inference import DATA_DIR, INTENT_ENCODER_DIR, INTENT_PATH, MODEL_DIR, Embedder, IntentHead
from src.training_utils import SEED, set_seed, write_manifest

EPOCHS = 8
BATCH = 16
ENCODER_LR = 3e-5   # small: nudge DistilBERT, don't overwrite it
HEAD_LR = 1e-3
# Minimum softmax confidence to give an FAQ answer; below it the bot says it is
# not sure and points to an advisor instead of guessing.
THRESHOLD = 0.5


def load_rows():
    rows = []
    with (DATA_DIR / "faq_kb.csv").open(newline="", encoding="utf-8-sig") as f:
        rows += [(r["question"], r["faq_id"]) for r in csv.DictReader(f)]
    with (DATA_DIR / "intent_train.csv").open(newline="", encoding="utf-8-sig") as f:
        rows += [(r["text"], r["faq_id"]) for r in csv.DictReader(f)]
    return list(dict.fromkeys(rows))  # drop exact duplicates, keep order


def fine_tune(texts, y, n_classes, seed=SEED):
    """Fine-tune a fresh DistilBERT + head on (texts, y). Returns (encoder, head)."""
    set_seed(seed)
    encoder, head = Embedder(), IntentHead(n_classes)
    opt = torch.optim.AdamW([{"params": encoder.model.parameters(), "lr": ENCODER_LR},
                             {"params": head.parameters(), "lr": HEAD_LR}], weight_decay=0.01)
    y = torch.as_tensor(y)
    rng = np.random.default_rng(seed)
    for epoch in range(EPOCHS):
        encoder.model.train(), head.train()
        order = rng.permutation(len(texts))
        total = 0.0
        for i in range(0, len(order), BATCH):
            batch = order[i:i + BATCH]
            logits = head(encoder.forward(encoder.tokenize([texts[j] for j in batch])))
            loss = torch.nn.functional.cross_entropy(logits, y[batch])
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(batch)
        print(f"  epoch {epoch + 1}/{EPOCHS}  loss {total / len(texts):.4f}", flush=True)
    encoder.model.eval(), head.eval()
    return encoder, head


@torch.no_grad()
def predict(encoder, head, texts):
    p = torch.softmax(head(encoder.embed(texts)), -1)
    return p.argmax(-1).numpy(), p.max(-1).values.numpy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cv", action="store_true", help="5-fold cross-validation instead of a 20%% hold-out")
    args = parser.parse_args()

    rows = load_rows()
    texts = np.array([t for t, _ in rows], dtype=object)
    labels = sorted({l for _, l in rows})
    y = np.array([labels.index(l) for _, l in rows])
    print(
        f"{len(rows)} training sentences, "
        f"{len(labels)} classifier classes"
    )

    if args.cv:
        splits = list(StratifiedKFold(5, shuffle=True, random_state=SEED).split(texts, y))
    else:
        splits = [train_test_split(np.arange(len(y)), test_size=0.2, stratify=y, random_state=SEED)]
    true, pred, conf = [], [], []
    for k, (tr, te) in enumerate(splits):
        print(f"Validation split {k + 1}/{len(splits)} ({len(tr)} train / {len(te)} unseen)")
        encoder, head = fine_tune(list(texts[tr]), y[tr], len(labels), seed=SEED + k)
        p, c = predict(encoder, head, list(texts[te]))
        true += list(y[te]); pred += list(p); conf += list(c)
    true, pred, conf = map(np.array, (true, pred, conf))
    acc, f1 = accuracy_score(true, pred), f1_score(true, pred, average="macro")
    # Count only confident predictions of supported FAQ targets as answers.
    predicted_labels = np.asarray(labels)[pred]

    kept = (
        (conf >= THRESHOLD)
        & (predicted_labels != "OUT_OF_SCOPE")
    )

    answered_accuracy = (
        float((pred[kept] == true[kept]).mean())
        if kept.any()
        else 0.0
    )

    print(f"Unseen-sentence accuracy {acc:.3f}, macro F1 {f1:.3f}")
    print(
        f"At confidence threshold {THRESHOLD}: "
        f"answers {kept.mean():.0%}, "
        f"accuracy on those {answered_accuracy:.3f}"
    )

    print("Training the final model on all sentences")
    encoder, head = fine_tune(list(texts), y, len(labels))
    MODEL_DIR.mkdir(exist_ok=True)
    encoder.model.save_pretrained(INTENT_ENCODER_DIR)
    encoder.tokenizer.save_pretrained(INTENT_ENCODER_DIR)
    torch.save({"state_dict": head.state_dict(), "labels": labels, "threshold": THRESHOLD}, INTENT_PATH)
    metrics = {"validation": "5-fold CV" if args.cv else "20% hold-out", "accuracy": round(float(acc), 4),
               "macro_f1": round(float(f1), 4), "answered_share": round(float(kept.mean()), 4),
               "rows": len(rows), "classes": len(labels)}
    write_manifest("intent", [DATA_DIR / "faq_kb.csv", DATA_DIR / "intent_train.csv"], metrics,
                   {"threshold": THRESHOLD, "epochs": EPOCHS, "batch": BATCH,
                    "encoder_lr": ENCODER_LR, "head_lr": HEAD_LR})
    print(f"Saved model/{INTENT_ENCODER_DIR.name}/ and model/{INTENT_PATH.name}")


if __name__ == "__main__":
    main()
