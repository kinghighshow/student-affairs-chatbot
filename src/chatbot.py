"""Response generator: FAQ retrieval, template answers and the off-ramp escalation logic (owner: Sultan).

Pipeline for every message (the order matters for safety):
1. Distress check: keyword list OR distress classifier -> escalate to an advisor.
   This runs first, so an FAQ answer is never shown to a student in distress.
2. Small talk (hello, thanks) and explicit requests for an advisor.
3. Intent classifier -> the FAQ answer from faq_kb.csv with its source.
4. Off-ramp: if the classifier is not confident enough, say so honestly and
   point to an advisor instead of guessing.

The response follows Eche's contract (documentation/eche/API_CONTRACT.md) and
adds "intent" and "faq_id" for Antonio's evaluation script.
"""
import csv
import re

from src.inference import DATA_DIR, Predictor

ADVISOR_URL = "https://studentsuccess.conestogac.on.ca/"
OUT_OF_SCOPE = "out_of_scope"

ESCALATION_REPLY = ("Thank you for telling me. You don't have to deal with this alone. "
                    "A Student Success Advisor can talk with you and help with your next step.")
FALLBACK_REPLY = ("I couldn't confidently match that to the student affairs FAQs I know. "
                  "I can help with tuition payments, OSAP, awards, refunds, registration and portal access. "
                  "For anything else or your personal situation, use Talk to an advisor.")
GREETINGS = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening"}
THANKS = {"thanks", "thank you", "thank you very much", "thx", "ty"}
ADVISOR_WORDS = re.compile(r"\b(advisor|adviser|counsellor|counselor|talk to (a|someone|a person|a human))\b")


def _short(text):
    return re.sub(r"[^a-z' ]", "", text.lower()).strip()


class ChatBot:
    def __init__(self, predictor=None):
        self.predictor = predictor or Predictor()
        with (DATA_DIR / "faq_kb.csv").open(newline="", encoding="utf-8-sig") as f:
            self.faqs = {row["faq_id"]: row for row in csv.DictReader(f)}

    def respond(self, message):
        # "kind" says which branch answered; "intent" stays out_of_scope unless an FAQ was given.
        base = {"reply": "", "escalate": False, "sources": [], "intent": OUT_OF_SCOPE, "faq_id": None, "kind": "fallback"}
        pred = self.predictor.predict(message)
        base["confidence"] = pred["intent_confidence"]

        if pred["distress"]:
            return dict(base, reply=ESCALATION_REPLY, escalate=True, advisor_url=ADVISOR_URL, intent="none", kind="distress")

        short = _short(message)
        if short in GREETINGS:
            return dict(base, reply="Hello! I can help with tuition payments, OSAP, awards, refunds, "
                                    "registration and portal access. What would you like to know?", kind="greeting")
        if short in THANKS:
            return dict(base, reply="You're welcome! Ask me anything else about student affairs.", kind="thanks")
        if ADVISOR_WORDS.search(message.lower()):
            return dict(base, reply="A Student Success Advisor can help. Use the advisor button to reach them.",
                        escalate=True, advisor_url=ADVISOR_URL, kind="advisor_request")

        if pred["intent_confidence"] < self.predictor.intent_threshold:
            return dict(base, reply=FALLBACK_REPLY)

        row = self.faqs[pred["faq_id"]]
        return dict(base, reply=row["answer"].replace("\\n", "\n"), intent=row["intent"], faq_id=row["faq_id"], kind="faq",
                    sources=[{"title": row["source_document"], "page": row["source_page"], "url": row["source_url"]}])
