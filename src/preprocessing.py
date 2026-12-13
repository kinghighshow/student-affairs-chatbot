"""Text cleaning, normalization and tokenization for student queries."""

import re
from functools import lru_cache


def clean(text: str) -> str:
    """Preserve existing model inputs while standardizing quotes and whitespace."""
    text = text.replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def normalize(text: str) -> str:
    """Return cleaned, lowercase text without removing meaningful content."""
    return clean(text).lower()


@lru_cache(maxsize=1)
def _get_nlp():
    """Create a reusable English tokenizer without downloading a model."""
    import spacy

    return spacy.blank("en")


def tokenize(text: str, *, lowercase: bool = True) -> list[str]:
    """Return spaCy word-level tokens for inspection, not transformer input."""
    prepared = normalize(text) if lowercase else clean(text)

    return [
        token.text
        for token in _get_nlp().make_doc(prepared)
        if not token.is_space
    ]