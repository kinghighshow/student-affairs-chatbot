"""Entry point for the Student Affairs chatbot. Starts the Flask app (owner: Sultan).

    python app.py                      # http://127.0.0.1:5000/
    python app.py --host 0.0.0.0       # reachable from a phone on the same Wi-Fi

Train the models first (once): python -m src.train_intent && python -m src.train_distress
"""
import argparse
import os

from dotenv import load_dotenv

from src.api import create_app

if __name__ == "__main__":
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    app = create_app()
    print(f"Student AI Support: http://{args.host}:{args.port}/", flush=True)
    app.run(host=args.host, port=args.port, debug=os.getenv("FLASK_DEBUG") == "1", use_reloader=False)
