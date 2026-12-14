"""Pre-demo check: are the locally trained models the frozen ones? (owner: Sultan)

Usage (from the project root, after training):  python -m src.check_models
(The DVC pipeline runs it as its last stage and keeps results/check_models.json.)

1. Loads both models exactly as the app does (fails clearly if any are missing).
2. Compares model/manifest.json with the frozen reference below: same training
   data, same DistilBERT revision, and validation metrics within tolerance.
3. Runs the demo messages through the chatbot and checks each gets the
   expected kind of reply (FAQ answer, escalation, clarification or fallback).

Exit code 0 means ready for the demo; 1 means retrain or investigate.
"""
import argparse
import json
import sys
from pathlib import Path

from src.chatbot import ChatBot
from src.inference import DATA_DIR, ENCODER_REVISION
from src.training_utils import data_hash

# Frozen on 14 Dec 2026 from the final data (commit 794d8d6). Metrics are the
# trainers' own validation scores; small differences between laptops (different
# CPUs or library builds) are allowed within TOLERANCE.
FROZEN = {
    "intent": {
        "data_sha256": {
            "faq_kb.csv": "9e4a6271cfab94a01a81ac3dcc093c298d09557579f222cb410aee4c2e411ebd",
            "intent_train.csv": "0dc8f6e93e01279bdd3dcb3b13d5d1761e704c72f04bf49f0d7b7dc09f275b8d",
        },
        "metrics": {"accuracy": 0.8276, "macro_f1": 0.7582},
    },
    "distress": {
        "data_sha256": {
            "distress_train.csv": "9f01ccadbb60ccf739186ef7e6b00bf72604d11f0c6ac3da416517dfc672fdbe",
        },
        "metrics": {"cv_accuracy": 0.9471, "cv_recall": 0.9778},
    },
}
KEYWORDS_SHA256 = "52ceaff3968af17484af209b3788f878594c4a05ac497d133d369d3f5e9fa529"
TOLERANCE = 0.03

# Messages for the live demo, with the reply kind (and FAQ) each must get.
DEMO = [
    ("How do I pay my tuition fees?", "faq", "FAQ001"),
    ("When do I need to sign my MSFAA for OSAP?", "faq", "FAQ009"),
    ("How do I register?", "clarification", None),
    ("What's the best pizza place near campus?", "fallback", None),
    ("This OSAP form is killing me lol, where do I sign the MSFAA?", "faq", "FAQ009"),
    ("How do I pay my fees? Also I honestly feel like giving up on everything", "distress", None),
    ("I just want to go to sleep and never wake up", "distress", None),
    ("I have nowhere to stay tonight and no money for food", "distress", None),
]


def check_manifest(manifest):
    problems = []
    for model, ref in FROZEN.items():
        entry = manifest.get(model)
        if not entry:
            problems.append(f"{model}: no manifest entry. Retrain with the current scripts.")
            continue
        if entry["encoder"]["revision"] != ENCODER_REVISION:
            problems.append(f"{model}: trained on a different DistilBERT revision.")
        for name, expected in ref["data_sha256"].items():
            if entry["data_sha256"].get(name) != expected:
                problems.append(f"{model}: trained on a different {name} than the frozen data.")
            elif data_hash(DATA_DIR / name) != expected:
                problems.append(f"{model}: {name} has changed since the freeze.")
        for name, expected in ref["metrics"].items():
            got = entry["metrics"].get(name)
            if got is None or abs(got - expected) > TOLERANCE:
                problems.append(f"{model}: {name} {got} differs from frozen {expected}.")
        print(f"{model:9} trained {entry['trained_at']}  "
              + "  ".join(f"{k} {entry['metrics'][k]}" for k in ref["metrics"])
              + f"  (torch {entry['versions']['torch']}, transformers {entry['versions']['transformers']})")
    if data_hash(DATA_DIR / "distress_keywords.txt") != KEYWORDS_SHA256:
        problems.append("distress_keywords.txt has changed since the freeze.")
    return problems


def check_demo(bot):
    problems = []
    for message, kind, faq_id in DEMO:
        r = bot.respond(message)
        ok = r["kind"] == kind and (faq_id is None or r["faq_id"] == faq_id)
        print(f"  {'ok  ' if ok else 'FAIL'} {r['kind']:13} {r['faq_id'] or '':28} {message}")
        if not ok:
            problems.append(f"demo: '{message}' gave {r['kind']}, expected {kind}.")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="also write the result as JSON (used by the DVC pipeline)")
    args = parser.parse_args()
    print("Loading models ...")
    bot = ChatBot()
    problems = check_manifest(bot.predictor.manifest)
    print("Demo messages:")
    problems += check_demo(bot)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps({"ready": not problems, "demo_messages": len(DEMO),
                                           "problems": problems}, indent=2), encoding="utf-8")
    if problems:
        print("\nNOT READY:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("\nREADY: models match the frozen reference and every demo message behaves as expected.")


if __name__ == "__main__":
    main()
