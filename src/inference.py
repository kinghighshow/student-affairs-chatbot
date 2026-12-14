"""Loads saved models, extracts DistilBERT embeddings and predicts intent and distress (owner: Sultan).

A sentence embedding is the mean of DistilBERT's last hidden states over the
real (non-padding) tokens, a 768-number vector. Each classifier is a small
PyTorch head on top of it:
- intent: DistilBERT fine-tuned together with its head (train_intent.py), saved
  in model/intent_encoder/ + model/intent_head.pt.
- distress: the original, frozen DistilBERT with a trained head
  (train_distress.py), saved in model/distress_head.pt.
"""
import json
import re
from pathlib import Path

import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer
from transformers.utils import logging as hf_logging

from src.preprocessing import clean

# DistilBERT's checkpoint includes a masked-language-model layer we do not use;
# hide the long "UNEXPECTED keys" load report and progress bars so the demo
# console stays readable.
hf_logging.set_verbosity_error()
hf_logging.disable_progress_bar()

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "model"
DATA_DIR = ROOT / "data" / "processed"
ENCODER_NAME = "distilbert-base-uncased"
# Frozen: the exact Hugging Face commit of distilbert-base-uncased we trained on,
# so a later update to the hub model cannot silently change our results.
ENCODER_REVISION = "12040accade4e8a0f71eabdb258fecc2e7e948be"
EMBED_DIM = 768
MAX_TOKENS = 128

INTENT_PATH = MODEL_DIR / "intent_head.pt"
INTENT_ENCODER_DIR = MODEL_DIR / "intent_encoder"
DISTRESS_PATH = MODEL_DIR / "distress_head.pt"
MANIFEST_PATH = MODEL_DIR / "manifest.json"


class Embedder:
    """DistilBERT encoder that turns sentences into 768-d vectors (mean pooling)."""

    def __init__(self, name=ENCODER_NAME):
        # The pinned revision applies to the hub model; a local folder (our
        # fine-tuned intent encoder) is loaded as saved.
        revision = ENCODER_REVISION if str(name) == ENCODER_NAME else None
        self.tokenizer = AutoTokenizer.from_pretrained(str(name), revision=revision)
        self.model = AutoModel.from_pretrained(str(name), revision=revision)
        self.model.eval()

    def tokenize(self, texts):
        return self.tokenizer([clean(t) for t in texts], padding=True, truncation=True,
                              max_length=MAX_TOKENS, return_tensors="pt")

    def forward(self, enc):
        """Mean-pooled embeddings with gradients (used when fine-tuning)."""
        hidden = self.model(input_ids=enc["input_ids"],
                            attention_mask=enc["attention_mask"]).last_hidden_state  # (batch, tokens, 768)
        mask = enc["attention_mask"].unsqueeze(-1).float()                           # ignore padding
        return (hidden * mask).sum(1) / mask.sum(1)

    @torch.no_grad()
    def embed(self, texts, batch_size=32):
        self.model.eval()
        return torch.cat([self.forward(self.tokenize(texts[i:i + batch_size]))
                          for i in range(0, len(texts), batch_size)])


class IntentHead(nn.Module):
    """Embedding -> FAQ id (one class per FAQ answer)."""

    def __init__(self, n_classes, hidden=256, dropout=0.3):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(EMBED_DIM, hidden), nn.ReLU(),
                                 nn.Dropout(dropout), nn.Linear(hidden, n_classes))

    def forward(self, x):
        return self.net(x)


class DistressHead(nn.Module):
    """Embedding -> one logit for 'this message needs a human advisor'."""

    def __init__(self, hidden=64, dropout=0.3):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(EMBED_DIM, hidden), nn.ReLU(),
                                 nn.Dropout(dropout), nn.Linear(hidden, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


def load_keywords(path=DATA_DIR / "distress_keywords.txt"):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [clean(l).lower() for l in lines if l.strip() and not l.lstrip().startswith("#")]


def keyword_hit(text, keywords):
    """True when a distress phrase appears as whole words in the message."""
    norm = " " + re.sub(r"[^a-z0-9' -]", " ", clean(text).lower()) + " "
    norm = re.sub(r"\s+", " ", norm)
    return next((k for k in keywords if f" {k} " in norm), None)


class Predictor:
    """Loads both trained heads and answers: is this distress, and which FAQ?"""

    def __init__(self, model_dir=MODEL_DIR):
        needed = (model_dir / INTENT_PATH.name, model_dir / INTENT_ENCODER_DIR.name, model_dir / DISTRESS_PATH.name)
        missing = [p.name for p in needed if not p.exists()]
        if missing:
            raise FileNotFoundError(
                f"Missing trained model(s) in {model_dir}: {', '.join(missing)}. "
                "Run: python -m src.train_intent && python -m src.train_distress")
        self.base = Embedder()                                       # frozen, for distress
        self.intent_encoder = Embedder(model_dir / INTENT_ENCODER_DIR.name)  # fine-tuned

        intent = torch.load(model_dir / INTENT_PATH.name, map_location="cpu")
        self.faq_ids = intent["labels"]
        self.intent_threshold = intent["threshold"]
        self.intent_head = IntentHead(len(self.faq_ids))
        self.intent_head.load_state_dict(intent["state_dict"])
        self.intent_head.eval()

        distress = torch.load(model_dir / DISTRESS_PATH.name, map_location="cpu")
        self.distress_threshold = distress["threshold"]
        self.distress_head = DistressHead()
        self.distress_head.load_state_dict(distress["state_dict"])
        self.distress_head.eval()

        self.keywords = load_keywords()
        # Written by the training scripts: versions, seed, data hashes and metrics.
        manifest = model_dir / MANIFEST_PATH.name
        self.manifest = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}

    @torch.no_grad()
    def predict(self, text):
        probs = torch.softmax(self.intent_head(self.intent_encoder.embed([text])), dim=-1)[0]
        conf, idx = probs.max(0)
        # Score the whole message and each sentence, so distress mixed into an
        # FAQ question ("How do I pay? Also I feel like giving up") is not
        # diluted by the FAQ part. The highest score counts.
        parts = [text] + [s for s in re.split(r"(?<=[.!?;])\s+", text) if s.strip() and s != text]
        distress_prob = torch.sigmoid(self.distress_head(self.base.embed(parts))).max().item()
        keyword = keyword_hit(text, self.keywords)
        return {
            "faq_id": self.faq_ids[idx.item()],
            "intent_confidence": round(conf.item(), 4),
            "distress_probability": round(distress_prob, 4),
            "distress_keyword": keyword,
            "distress": bool(keyword) or distress_prob >= self.distress_threshold,
        }
