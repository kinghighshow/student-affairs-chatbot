"""DVC stage 2, preprocess: clean the training text and check it fits the
encoder (owner: Sultan, cleaning rules by John in src/preprocessing.py).

Usage (from the project root):  python -m src.prepare_data   (or: dvc repro preprocess)

Applies src.preprocessing.clean (curly quotes to straight, whitespace collapsed)
to every training sentence. The cleaning is deliberately light: DistilBERT was
pretrained on natural text, so stop-word removal, stemming or stripping
punctuation would remove signal it uses ("not", "?", "$"), and negation matters
for both tasks. The same clean() runs again at inference inside the encoder, so
training and serving see identical text.

Also measures DistilBERT subword lengths to confirm MAX_TOKENS (128) truncates
nothing.

Outputs:
- data/prepared/intent.csv, data/prepared/distress.csv  (cleaned training tables)
- results/data/preprocess_report.json                    (DVC metrics)
"""
import csv
import json
import statistics

from transformers import AutoTokenizer

from src.inference import ENCODER_NAME, ENCODER_REVISION, MAX_TOKENS
from src.ingest import DISTRESS_ROWS, INTENT_ROWS, REPORT_DIR, ROOT, write_rows
from src.preprocessing import clean, tokenize

PREPARED = ROOT / "data" / "prepared"
INTENT_PREPARED = PREPARED / "intent.csv"
DISTRESS_PREPARED = PREPARED / "distress.csv"


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def length_stats(values):
    return {"mean": round(statistics.mean(values), 2), "median": statistics.median(values), "max": max(values)}


def main():
    tokenizer = AutoTokenizer.from_pretrained(ENCODER_NAME, revision=ENCODER_REVISION)
    report = {}
    for name, src, dst, extra in (("intent", INTENT_ROWS, INTENT_PREPARED, ["faq_id"]),
                                  ("distress", DISTRESS_ROWS, DISTRESS_PREPARED, ["label", "category"])):
        rows = read_rows(src)
        cleaned = [clean(r["text"]) for r in rows]
        # No second de-duplication here: dropping rows that only differ in
        # whitespace would change the frozen training set. Report them instead.
        keys = [(c.lower(), *(r[k] for k in extra)) for c, r in zip(cleaned, rows)]
        subwords = [len(tokenizer(c)["input_ids"]) for c in cleaned]
        words = [len(tokenize(c)) for c in cleaned]
        report[name] = {
            "rows": len(rows),
            "rows_changed_by_cleaning": sum(c != r["text"] for c, r in zip(cleaned, rows)),
            "case_insensitive_duplicates": len(keys) - len(set(keys)),
            "words": length_stats(words),
            "subword_tokens": length_stats(subwords),
            "truncated_at_max_tokens": sum(n > MAX_TOKENS for n in subwords),
        }
        write_rows(dst, ["text", *extra], [[c, *(r[k] for k in extra)] for c, r in zip(cleaned, rows)])
        print(f"{name:8} {len(rows)} rows, {report[name]['rows_changed_by_cleaning']} changed by cleaning, "
              f"longest {report[name]['subword_tokens']['max']} subword tokens (limit {MAX_TOKENS})")
    report["max_tokens"] = MAX_TOKENS
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "preprocess_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {PREPARED.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
