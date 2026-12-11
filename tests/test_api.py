"""Contract tests for the Flask API (owner: Sultan). Uses a fake bot, so it runs
without the trained models: python -m pytest tests/test_api.py"""
import pytest

from src.api import create_app


class FakeBot:
    def respond(self, message):
        if "boom" in message:
            raise RuntimeError("model failure")
        return {"reply": "ok", "escalate": False, "sources": [], "intent": "out_of_scope", "faq_id": None}


@pytest.fixture
def client():
    return create_app(bot=FakeBot()).test_client()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"


def test_serves_chat_page_and_assets(client):
    assert client.get("/").status_code == 200
    assert client.get("/js/config.js").status_code == 200


def test_chat_returns_contract_fields(client):
    body = client.post("/chat", json={"message": "  How do I pay?  "}).get_json()
    assert body["reply"] == "ok" and body["escalate"] is False and isinstance(body["sources"], list)


@pytest.mark.parametrize("payload", [{"message": ""}, {"message": "   "}, {"message": 5}, {}, ["x"]])
def test_rejects_bad_messages(client, payload):
    assert client.post("/chat", json=payload).status_code == 400


def test_rejects_non_json_and_too_long(client):
    assert client.post("/chat", data="hello").status_code == 400
    assert client.post("/chat", json={"message": "a" * 2001}).status_code == 400


def test_model_error_is_500_json(client):
    r = client.post("/chat", json={"message": "boom"})
    assert r.status_code == 500 and "error" in r.get_json()
