"""Tests for unsupported FAQ predictions and safe fallback behavior."""

import pytest

from src.chatbot import ChatBot, FALLBACK_REPLY


class StubPredictor:
    intent_threshold = 0.5

    def __init__(
        self,
        faq_id="OUT_OF_SCOPE",
        confidence=0.99,
        distress=False
    ):
        self.faq_id = faq_id
        self.confidence = confidence
        self.distress = distress

    def predict(self, message):
        return {
            "faq_id": self.faq_id,
            "intent_confidence": self.confidence,
            "distress": self.distress
        }


@pytest.mark.parametrize("faq_id", [
    "OUT_OF_SCOPE",
    "UNKNOWN_FAQ",
    None
])
def test_unsupported_prediction_returns_fallback(faq_id):
    bot = ChatBot(StubPredictor(faq_id=faq_id))

    response = bot.respond("Where is the campus cafeteria?")

    assert response["kind"] == "fallback"
    assert response["intent"] == "out_of_scope"
    assert response["reply"] == FALLBACK_REPLY
    assert response["faq_id"] is None
    assert response["sources"] == []
    assert response["escalate"] is False


def test_low_confidence_supported_prediction_returns_fallback():
    bot = ChatBot(
        StubPredictor(faq_id="FAQ001", confidence=0.2)
    )

    response = bot.respond("How do I pay my tuition?")

    assert response["kind"] == "fallback"
    assert response["sources"] == []


def test_confident_supported_prediction_returns_faq():
    bot = ChatBot(
        StubPredictor(faq_id="FAQ001", confidence=0.99)
    )

    response = bot.respond("How do I pay my tuition?")

    assert response["kind"] == "faq"
    assert response["faq_id"] == "FAQ001"
    assert response["intent"] == "fee_payment"
    assert response["sources"]
    assert response["escalate"] is False


def test_distress_takes_priority_over_unsupported_prediction():
    bot = ChatBot(
        StubPredictor(
            faq_id="OUT_OF_SCOPE",
            confidence=0.99,
            distress=True
        )
    )

    response = bot.respond("Test distress message")

    assert response["kind"] == "distress"
    assert response["escalate"] is True
    assert response["sources"] == []


def test_greeting_remains_available():
    bot = ChatBot(StubPredictor())

    response = bot.respond("Hello")

    assert response["kind"] == "greeting"
    assert response["escalate"] is False