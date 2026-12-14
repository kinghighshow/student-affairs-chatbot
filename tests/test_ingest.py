"""Tests for the DVC ingest stage's data checks (owner: Sultan). Run without trained models."""
import shutil

from src.ingest import PROCESSED, TEST_SET, build_intent_rows, validate


def copy_data(tmp_path):
    data = tmp_path / "processed"
    shutil.copytree(PROCESSED, data)
    test_set = tmp_path / "test_set.csv"
    shutil.copy(TEST_SET, test_set)
    return data, test_set


def test_committed_data_passes_every_check():
    problems, facts = validate()
    assert problems == []
    assert facts["test_leakage"] == 0
    assert facts["intent_classes"] == 26


def test_intent_rows_are_kb_questions_plus_paraphrases_without_duplicates():
    rows = build_intent_rows()
    assert len(rows) == len(set(rows))
    assert rows[0] == ("How can I pay my tuition fees?", "FAQ001")


def test_detects_test_question_leaking_into_training(tmp_path):
    data, test_set = copy_data(tmp_path)
    leaked = test_set.read_text(encoding="utf-8").splitlines()[1].split(",")[0]
    with (data / "intent_train.csv").open("a", encoding="utf-8") as f:
        f.write(f"FAQ001,{leaked},fee_payment\n")
    problems, _ = validate(data, test_set)
    assert any("leakage" in p for p in problems)


def test_detects_unknown_faq_id_and_bad_distress_label(tmp_path):
    data, test_set = copy_data(tmp_path)
    with (data / "intent_train.csv").open("a", encoding="utf-8") as f:
        f.write("FAQ999,a brand new question,mystery\n")
    with (data / "distress_train.csv").open("a", encoding="utf-8") as f:
        f.write("some text,2,other\n")
    problems = " ".join(validate(data, test_set)[0])
    assert "unknown faq_id FAQ999" in problems
    assert "labels must be 0/1" in problems
