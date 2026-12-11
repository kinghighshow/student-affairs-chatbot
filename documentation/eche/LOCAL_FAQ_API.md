# Local FAQ API

Run `python3 preview_ui.py` and open http://127.0.0.1:8010/ without `?demo=1`.

The original preview returned 503 for every POST. It now validates `/chat` requests and uses `src/faq_service.py` to retrieve existing answers from `faq_kb.csv`, indexed with `intent_train.csv` paraphrases. Responses include the source document, page and URL. Unknown questions return a clarification instead of fabricated information. Existing distress phrases take priority and trigger advisor support.

This is a lexical retrieval baseline, not trained DistilBERT inference or a validated distress classifier. The datasets remain unchanged. The FAQ material is from Winter 2024; answers retain their currency caveat. No model accuracy claims are made. No external API or key is needed. The Flask/team-model stubs remain available for later integration.

Verification: 7 Python tests cover actual HTTP responses, suggestions, unknown questions, keyword escalation, malformed/oversized requests and static serving. A Chrome check sent all three suggested questions through the running API without mocks and verified sourced answers. Run `python3 -m unittest discover -s tests -p 'test_faq_service.py' -v` to repeat the API tests.

The preview also provides `GET /health`, returning `{"status":"ok","mode":"local_faq"}`. The UI polls every 10 seconds. For phone testing use `python3 preview_ui.py --host 0.0.0.0 --port 8011`; use the laptop’s LAN IP on the same network. Keep the process running.
