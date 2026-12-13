"""Tests for student-query preprocessing."""

import pytest

from src.preprocessing import clean, normalize, tokenize


@pytest.mark.parametrize("text, expected", [
    ("  How\t do I\n pay?  ", "How do I pay?"),
    ("I can’t log in.", "I can't log in."),
    ("‘OSAP’", "'OSAP'"),
    (" \n\t ", ""),
    ("", ""),
    ("Fees: $200, 50%, 3–5 days.", "Fees: $200, 50%, 3–5 days."),
])
def test_clean(text, expected):
    assert clean(text) == expected

    # Cleaning an already cleaned string must not change it.
    assert clean(clean(text)) == expected


def test_normalize_preserves_negation_and_numbers():
    assert normalize("  I CAN’T pay $200. ") == "i can't pay $200."


def test_tokenize_preserves_meaningful_tokens():
    tokens = tokenize("I can't pay $200.")

    assert tokens == [
        "i", "ca", "n't", "pay", "$", "200", "."
    ]


def test_tokenize_preserves_case_when_requested():
    assert tokenize(
        "OSAP FAQ",
        lowercase=False
    ) == ["OSAP", "FAQ"]


def test_tokenize_empty_text():
    assert tokenize(" \t ") == []