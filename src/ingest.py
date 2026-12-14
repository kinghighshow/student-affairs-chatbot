"""DVC stage 1, ingest: load the versioned datasets, validate them and assemble
the training tables (owner: Sultan, data from John and Antonio).

Usage (from the project root):  python -m src.ingest   (or: dvc repro ingest)

Inputs (versioned in git): data/processed/faq_kb.csv, intent_train.csv,
distress_train.csv, distress_keywords.txt and the test set tests/test_set.csv.
The FAQ PDFs in data/raw/ are turned into these CSVs by John's knowledge-base
notebook (manual review plus paraphrase generation), so the automated pipeline
starts from the reviewed CSVs. If the PDFs are present their hashes are logged.

Checks (the stage fails on any problem, so a broken file never reaches training):
- required columns present, no empty text, distress labels are 0/1;
- every training faq_id exists in the knowledge base (or is OUT_OF_SCOPE) and
  its intent name matches the knowledge base;
- no test question appears in any training file (leakage);
- every intent the test set expects is one the system can produce.

Outputs:
- data/interim/intent_rows.csv    FAQ questions + paraphrases, exact duplicates dropped
- data/interim/distress_rows.csv  distress training rows
- results/data/ingest_report.json class counts and check results (DVC metrics)
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
REPORT_DIR = ROOT / "results" / "data"
TEST_SET = ROOT / "tests" / "test_set.csv"

INTENT_ROWS = INTERIM / "intent_rows.csv"
DISTRESS_ROWS = INTERIM / "distress_rows.csv"
OUT_OF_SCOPE_ID = "OUT_OF_SCOPE"


def read_csv(path, required):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = set(required) - set(rows[0] if rows else {})
    if missing:
        raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
    return rows


def build_intent_rows(processed=PROCESSED):
    """(text, faq_id) training pairs: each FAQ's own question plus John's
    paraphrases, exact duplicates dropped in order. The trainer uses this same
    function, so the DVC pipeline and a plain `python -m src.train_intent`
    train on identical rows."""
    kb = read_csv(processed / "faq_kb.csv", ["faq_id", "intent", "question", "answer"])
    train = read_csv(processed / "intent_train.csv", ["faq_id", "text", "intent"])
    rows = [(r["question"], r["faq_id"]) for r in kb] + [(r["text"], r["faq_id"]) for r in train]
    return list(dict.fromkeys(rows))


def build_distress_rows(processed=PROCESSED):
    rows = read_csv(processed / "distress_train.csv", ["text", "label", "category"])
    return [(r["text"], int(r["label"]), r["category"]) for r in rows]


def _key(text):
    return " ".join(text.lower().split())


def validate(processed=PROCESSED, test_set=TEST_SET):
    """Return (problems, facts) for the datasets; problems empty means usable."""
    problems = []
    kb = read_csv(processed / "faq_kb.csv", ["faq_id", "intent", "question", "answer"])
    train = read_csv(processed / "intent_train.csv", ["faq_id", "text", "intent"])
    distress = read_csv(processed / "distress_train.csv", ["text", "label", "category"])
    tests = read_csv(test_set, ["text", "expected_intent", "expected_escalation", "category"])
    keywords = [l for l in (processed / "distress_keywords.txt").read_text(encoding="utf-8").splitlines()
                if l.strip() and not l.lstrip().startswith("#")]

    kb_intent = {r["faq_id"]: r["intent"] for r in kb}
    if len(kb_intent) != len(kb):
        problems.append("faq_kb.csv: duplicate faq_id")
    for name, rows in (("faq_kb.csv", kb), ("intent_train.csv", train), ("distress_train.csv", distress)):
        empty = sum(1 for r in rows if not (r.get("text") or r.get("question") or "").strip())
        if empty:
            problems.append(f"{name}: {empty} empty text rows")
    for r in train:
        if r["faq_id"] == OUT_OF_SCOPE_ID:
            continue
        if r["faq_id"] not in kb_intent:
            problems.append(f"intent_train.csv: unknown faq_id {r['faq_id']}")
        elif kb_intent[r["faq_id"]] != r["intent"]:
            problems.append(f"intent_train.csv: {r['faq_id']} labelled {r['intent']}, knowledge base says {kb_intent[r['faq_id']]}")
    bad_labels = {r["label"] for r in distress} - {"0", "1"}
    if bad_labels:
        problems.append(f"distress_train.csv: labels must be 0/1, found {sorted(bad_labels)}")
    if not keywords:
        problems.append("distress_keywords.txt is empty")

    training_text = {_key(t) for t in [r["question"] for r in kb] + [r["text"] for r in train] + [r["text"] for r in distress]}
    leaked = [r["text"] for r in tests if _key(r["text"]) in training_text]
    if leaked:
        problems.append(f"test set leakage: {len(leaked)} test questions appear in training data: {leaked[:3]}")
    allowed = set(kb_intent.values()) | {"out_of_scope", "none"}
    unknown = sorted({r["expected_intent"] for r in tests} - allowed)
    if unknown:
        problems.append(f"test_set.csv: expected intents the system cannot produce: {unknown}")

    intent_rows = build_intent_rows(processed)
    facts = {
        "faq_answers": len(kb),
        "intent_classes": len({f for _, f in intent_rows}),
        "intent_rows": len(intent_rows),
        "intent_rows_out_of_scope": sum(1 for _, f in intent_rows if f == OUT_OF_SCOPE_ID),
        "intent_rows_per_class_min": min(Counter(f for _, f in intent_rows).values()),
        "intent_rows_per_class_max": max(Counter(f for _, f in intent_rows).values()),
        "distress_rows": len(distress),
        "distress_positive": sum(r["label"] == "1" for r in distress),
        "distress_categories": dict(sorted(Counter(r["category"] for r in distress).items())),
        "distress_keywords": len(keywords),
        "test_rows": len(tests),
        "test_categories": dict(sorted(Counter(r["category"] for r in tests).items())),
        "test_leakage": len(leaked),
        "intent_class_counts": dict(sorted(Counter(f for _, f in intent_rows).items())),
    }
    return problems, facts


def raw_pdf_hashes(raw=RAW):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(raw.glob("*.pdf"))}


def write_rows(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main():
    problems, facts = validate()
    facts["raw_pdfs"] = raw_pdf_hashes() or "not present (optional: only the knowledge-base notebook reads them)"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "ingest_report.json").write_text(
        json.dumps({"problems": problems, **facts}, indent=2), encoding="utf-8")
    if problems:
        print("Data validation FAILED:\n  " + "\n  ".join(problems))
        sys.exit(1)
    intent_rows = build_intent_rows()
    write_rows(INTENT_ROWS, ["text", "faq_id"], intent_rows)
    write_rows(DISTRESS_ROWS, ["text", "label", "category"], build_distress_rows())
    print(f"Validated. {facts['intent_rows']} intent rows over {facts['intent_classes']} classes, "
          f"{facts['distress_rows']} distress rows ({facts['distress_positive']} positive), "
          f"{facts['test_rows']} test rows, no leakage.")
    print(f"Wrote {INTENT_ROWS.relative_to(ROOT)} and {DISTRESS_ROWS.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
