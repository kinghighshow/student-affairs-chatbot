"""Flask routes: the /chat endpoint and serving the static chat page (owner: Sultan).

Endpoints (contract: documentation/eche/API_CONTRACT.md):
    GET  /         Eche's chat page (static/index.html and its assets)
    GET  /health   {"status": "ok", "mode": "trained_models"}
    POST /chat     {"message": "..."} -> {"reply", "escalate", "sources", "advisor_url"?,
                                          "intent", "faq_id", "confidence"}
"""
import logging
from pathlib import Path

from flask import Flask, jsonify, request

from src.chatbot import ChatBot

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"
MAX_CHARS = 2000

log = logging.getLogger(__name__)


def create_app(bot=None):
    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    bot = bot or ChatBot()  # loads the models once, at start-up

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        return jsonify(status="ok", mode="trained_models")

    @app.post("/chat")
    def chat():
        data = request.get_json(silent=True)
        message = data.get("message") if isinstance(data, dict) else None
        if not isinstance(message, str) or not message.strip():
            return jsonify(error="Send JSON like {\"message\": \"your question\"}"), 400
        if len(message) > MAX_CHARS:
            return jsonify(error=f"message must be at most {MAX_CHARS} characters"), 400
        try:
            return jsonify(bot.respond(message.strip()))
        except Exception:
            log.exception("chat failed")
            return jsonify(error="The assistant could not answer safely. Please try again."), 500

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Request body too large"), 413

    return app
