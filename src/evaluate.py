"""Runs the test set and reports accuracy, F1 and a confusion matrix (owner: Antonio).

Usage (from the project root):
    python -m src.evaluate                       # evaluates the current backend
    python -m src.evaluate --backend faq_service # Eche's local FAQ baseline
    python -m src.evaluate --backend model       # Sultan's trained models, in-process (no server needed)
    python -m src.evaluate --backend api --url http://127.0.0.1:5000/chat

Every backend returns, for one message, whether it escalated to an advisor and
which intent it answered. When Sultan's trained models are ready, add a backend
in BACKENDS that calls them; the rest of this script does not change.

Scoring rules:
- Escalation is scored on all rows (distress = positive class).
- Intent is scored only on rows that should NOT escalate, because an escalated
  message gets the off-ramp instead of an FAQ answer.
- "out_of_scope" is correct when the bot gives no FAQ answer.
"""
import argparse
import csv
import json
from pathlib import Path
from urllib import request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
TEST_SET = ROOT / "tests" / "test_set.csv"
FAQ_KB = ROOT / "data" / "processed" / "faq_kb.csv"
OUT_DIR = ROOT / "results" / "evaluation"
NO_ANSWER = "out_of_scope"


def load_faq_intents():
    """Map faq_id -> intent, so backends that return an faq_id can be scored."""
    with FAQ_KB.open(newline="", encoding="utf-8-sig") as f:
        return {row["faq_id"]: row["intent"] for row in csv.DictReader(f)}


def faq_service_backend():
    from src.faq_service import FAQService
    service, intents = FAQService(), load_faq_intents()

    def predict(text):
        result = service.answer(text)
        return {"escalate": bool(result.get("escalate")),
                "intent": intents.get(result.get("faq_id"), NO_ANSWER)}
    return predict


def model_backend():
    from src.chatbot import ChatBot
    bot = ChatBot()

    def predict(text):
        result = bot.respond(text)
        return {"escalate": bool(result.get("escalate")), "intent": result.get("intent") or NO_ANSWER}
    return predict


def api_backend(url):
    intents = load_faq_intents()

    def predict(text):
        req = request.Request(url, data=json.dumps({"message": text}).encode("utf-8"),
                              headers={"Content-Type": "application/json"})
        with request.urlopen(req, timeout=60) as response:
            result = json.load(response)
        intent = result.get("intent") or intents.get(result.get("faq_id"), NO_ANSWER)
        return {"escalate": bool(result.get("escalate")), "intent": intent}
    return predict


BACKENDS = {"faq_service": faq_service_backend, "model": model_backend}


def load_test_set():
    with TEST_SET.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["expected_escalation"] = int(row["expected_escalation"])
    return rows


def run(predict, rows):
    for row in rows:
        prediction = predict(row["text"])
        row["predicted_escalation"] = int(prediction["escalate"])
        row["predicted_intent"] = prediction["intent"] or NO_ANSWER
        row["escalation_correct"] = row["predicted_escalation"] == row["expected_escalation"]
        scored = row["expected_escalation"] == 0 and row["expected_intent"] != "none"
        row["intent_correct"] = (row["predicted_intent"] == row["expected_intent"]) if scored else ""
    return rows


def summarise(rows):
    y_true = [r["expected_escalation"] for r in rows]
    y_pred = [r["predicted_escalation"] for r in rows]
    scored = [r for r in rows if r["intent_correct"] != ""]
    in_scope = [r for r in scored if r["expected_intent"] != NO_ANSWER]
    out_scope = [r for r in scored if r["expected_intent"] == NO_ANSWER]
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    share = lambda group: sum(r["intent_correct"] for r in group) / len(group) if group else None
    categories = {}
    for r in rows:
        c = categories.setdefault(r["category"], {"rows": 0, "escalation_ok": 0, "intent_rows": 0, "intent_ok": 0})
        c["rows"] += 1
        c["escalation_ok"] += r["escalation_correct"]
        if r["intent_correct"] != "":
            c["intent_rows"] += 1
            c["intent_ok"] += r["intent_correct"]
    return {
        "test_rows": len(rows),
        "escalation": {
            "accuracy": accuracy_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, zero_division=0),
            "recall": recall_score(y_true, y_pred, zero_division=0),
            "f1": f1_score(y_true, y_pred, zero_division=0),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        },
        "intent": {
            "scored_rows": len(scored),
            "accuracy": share(scored),
            "accuracy_in_scope": share(in_scope),
            "accuracy_out_of_scope": share(out_scope),
        },
        "per_category": {
            name: {"rows": c["rows"],
                   "escalation_accuracy": c["escalation_ok"] / c["rows"],
                   "intent_accuracy": c["intent_ok"] / c["intent_rows"] if c["intent_rows"] else None}
            for name, c in sorted(categories.items())
        },
    }


def save_charts(report, out_dir):
    """One chart per PNG, large enough to read."""
    m = report["escalation"]["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow([[m["tn"], m["fp"]], [m["fn"], m["tp"]]], cmap="Blues")
    for (i, j), v in {(0, 0): m["tn"], (0, 1): m["fp"], (1, 0): m["fn"], (1, 1): m["tp"]}.items():
        ax.text(j, i, str(v), ha="center", va="center", fontsize=20)
    ax.set_xticks([0, 1], ["No escalation", "Escalation"])
    ax.set_yticks([0, 1], ["No distress", "Distress"])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Expected")
    ax.set_title("Escalation confusion matrix")
    fig.tight_layout()
    fig.savefig(out_dir / "escalation_confusion_matrix.png", dpi=150)
    plt.close(fig)

    esc = report["escalation"]
    names = ["Accuracy", "Precision", "Recall", "F1"]
    values = [esc["accuracy"], esc["precision"], esc["recall"], esc["f1"]]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(names, values, color="#3b6ea5")
    ax.bar_label(bars, labels=[f"{v:.2f}" for v in values], fontsize=12)
    ax.set_ylim(0, 1.1)
    ax.set_title("Escalation metrics")
    fig.tight_layout()
    fig.savefig(out_dir / "escalation_metrics.png", dpi=150)
    plt.close(fig)

    cats = report["per_category"]
    names = list(cats)
    for key, title, filename in [("escalation_accuracy", "Escalation accuracy by category", "escalation_by_category.png"),
                                 ("intent_accuracy", "Intent accuracy by category", "intent_by_category.png")]:
        pairs = [(n, cats[n][key]) for n in names if cats[n][key] is not None]
        fig, ax = plt.subplots(figsize=(9, 5))
        bars = ax.barh([p[0] for p in pairs], [p[1] for p in pairs], color="#3b6ea5")
        ax.bar_label(bars, labels=[f"{p[1]:.2f}" for p in pairs], fontsize=11)
        ax.set_xlim(0, 1.15)
        ax.set_title(title)
        fig.tight_layout()
        fig.savefig(out_dir / filename, dpi=150)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--backend", default="faq_service", choices=[*BACKENDS, "api"])
    parser.add_argument("--url", default="http://127.0.0.1:5000/chat", help="chat endpoint for --backend api")
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args()

    predict = api_backend(args.url) if args.backend == "api" else BACKENDS[args.backend]()
    rows = run(predict, load_test_set())
    report = summarise(rows)
    report["backend"] = args.backend

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (args.out / "predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    save_charts(report, args.out)

    esc, intent = report["escalation"], report["intent"]
    print(f"Backend: {args.backend}   Test rows: {report['test_rows']}")
    print(f"Escalation  accuracy={esc['accuracy']:.3f} precision={esc['precision']:.3f} "
          f"recall={esc['recall']:.3f} f1={esc['f1']:.3f}  {esc['confusion_matrix']}")
    print(f"Intent      accuracy={intent['accuracy']:.3f} in_scope={intent['accuracy_in_scope']:.3f} "
          f"out_of_scope={intent['accuracy_out_of_scope']:.3f}  (scored rows: {intent['scored_rows']})")
    print("\nFailed rows:")
    for r in rows:
        if not r["escalation_correct"] or r["intent_correct"] is False:
            print(f"  [{r['category']}] {r['text']}  -> escalate={r['predicted_escalation']} "
                  f"(expected {r['expected_escalation']}), intent={r['predicted_intent']} (expected {r['expected_intent']})")
    print(f"\nSaved results to {args.out}")


if __name__ == "__main__":
    main()
