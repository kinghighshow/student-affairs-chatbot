"""Registration clarification must not override specific FAQs or support routing."""
import pytest
from src.chatbot import ChatBot

class Predictor:
    intent_threshold = 0.5
    def __init__(self, confidence=0.41, distress=False):
        self.confidence, self.distress = confidence, distress
    def predict(self, message):
        return {"intent_confidence": self.confidence, "distress": self.distress, "faq_id": "FAQ020"}

@pytest.mark.parametrize("message", ["how do i register", "How can I register?", "I need to enroll", "Help with registration", "  HOW DO I REGISTER?  "])
def test_broad_registration_clarifies(message):
    reply = ChatBot(Predictor()).respond(message)
    assert reply["kind"] == "clarification"
    assert "elective, changing a course, or accessing your timetable" in reply["reply"]
    assert not reply["escalate"] and not reply["sources"] and reply["faq_id"] is None

def test_ambiguous_question_clarifies_even_if_model_confident():
    assert ChatBot(Predictor(0.99)).respond("How do I register?")["kind"] == "clarification"

def test_specific_registration_still_returns_sourced_faq():
    reply = ChatBot(Predictor(0.99)).respond("How do I register for an elective course?")
    assert reply["kind"] == "faq" and reply["faq_id"] == "FAQ020" and reply["sources"]

def test_unrelated_registration_keeps_fallback():
    assert ChatBot(Predictor()).respond("How do I register a car?")["kind"] == "fallback"

def test_distress_remains_first():
    assert ChatBot(Predictor(distress=True)).respond("How do I register?")["escalate"]

def test_advisor_request_remains_first():
    assert ChatBot(Predictor()).respond("I need an advisor to help me register")["kind"] == "advisor_request"

@pytest.mark.parametrize("message", ["Sure", "Okay!", "got it", "Yes", "Sounds good."])
def test_acknowledgements_do_not_fall_back(message):
    reply = ChatBot(Predictor()).respond(message)
    assert reply["kind"] == "acknowledgement" and not reply["sources"]

def test_acknowledgement_prefix_does_not_swallow_question():
    reply = ChatBot(Predictor(0.99)).respond("Sure, how do I register for an elective?")
    assert reply["kind"] == "faq"

def test_acknowledgement_does_not_override_distress():
    assert ChatBot(Predictor(distress=True)).respond("Sure")["escalate"]
