# User Manual

AI-Enhanced Self-Service Portal for Student Affairs | CSCN8010 Final Project
Prepared by Antonio (documentation owner), with the chat interface guide by Echezona Oji | December 2026

This chatbot answers routine Student Affairs questions about tuition fees, OSAP, awards, refunds, registration and portal access, using Conestoga's official Winter 2024 FAQs. If a message shows signs of distress, it does not answer: it directs the student to a Student Success Advisor.

It is a student proof of concept, not an official Conestoga College service.

---

## Part 1. For students: using the chat

### Ask a question

1. Open the chat page (for the local demo: http://127.0.0.1:5000/).
2. Check the status at the top says **Online**. If it says Offline, the server is not running (see Part 2).
3. Type your question, or pick one of the suggested questions. **Enter** sends it; **Shift+Enter** adds a new line.
4. Thinking dots appear while the bot works, then the answer appears. **Stop** cancels the wait or stops the answer appearing.

### Read the answer

- Every FAQ answer shows its **source**: the official document, page and link. Follow the link to confirm the information, because the FAQs are from Winter 2024 and policies may have changed.
- **Copy** under an answer copies it. On a phone using an http:// address, the browser may block copying; the page tells you if it fails.
- Hover over or tab to a message to see its time.
- If a request fails, use **Try again**. **New Chat** clears the conversation; refreshing the page also clears it.

### What the bot will say in each case

| You write | The bot does |
|---|---|
| A question covered by the FAQs ("How do I pay my tuition?") | Gives the official answer with its source |
| A question it cannot match with confidence | Says it is not sure, lists what it can help with, and points to an advisor instead of guessing |
| A question outside the FAQ topics ("Where can I buy a parking permit?") | Says it cannot answer that, lists what it can help with, and points to an advisor |
| A broad question like "How do I register?" | Asks whether you mean an elective, a course change or your timetable |
| "Hi", "Thanks" or "OK" | Replies briefly and invites a question |
| "I want to talk to an advisor" | Points you to the advisor button |
| A message that shows distress (feeling hopeless, unsafe, not eating, thoughts of not wanting to live) | Does not answer the question. Shows a supportive message and opens a window with **Find advisor support** (opens the advisor website) and **Cancel** (closes the window) |

### Talk to an advisor

The **Talk to an advisor** button is always visible. It opens Conestoga's Student Success website, where you can reach a Student Success Advisor.

The button only opens the website: it does **not** send your conversation to anyone and does **not** book an appointment.

**If you are in danger right now, call 911.**

### Privacy and limits

- Do not type student IDs, passwords, or credit card or bank details. The bot does not need them and cannot access your student account.
- The bot only knows the 25 FAQ topics it was trained on. For anything about your personal situation, talk to an advisor or the Office of the Registrar.
- It can be wrong. Always confirm fees, deadlines and OSAP details with the official source link or with the college.

---

## Part 2. For the team and graders: installing and running

### Requirements

- Python 3.12 (tested on Windows with VS Code; also works on macOS and Linux)
- About 1 GB free disk space (PyTorch, transformers and the trained models)
- Internet access the first time, to download DistilBERT

### Install

From the project folder:

```bash
python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Train the models (once)

The trained weights are not stored in git (about 260 MB), so each computer trains them once:

```bash
python -m src.train_intent          # about 2-4 minutes on a laptop CPU
python -m src.train_distress        # about 10 seconds
```

The models are saved in `model/`.

### Run the chatbot

```bash
python app.py
```

Open http://127.0.0.1:5000/ in a browser. Leave the terminal open: closing it, or pressing Ctrl+C, stops the chatbot.

To try it from a phone on the same Wi-Fi: run `python app.py --host 0.0.0.0` and open `http://<your-laptop-IP>:5000/` on the phone.

### Evaluate it

With `python app.py` running, open a second terminal in the project folder:

```bash
.venv\Scripts\activate
python -m src.evaluate --backend api
```

This runs the 70 questions in `tests/test_set.csv` and saves `metrics.json`, `predictions.csv` and 4 charts in `results/evaluation/`. The results are explained in [evaluation_report.md](evaluation_report.md).

### Run the tests

```bash
python -m pytest tests/
```

### How a message is handled

1. The page sends the message to the Flask API (`POST /chat`).
2. **Distress check first:** the keyword list (`data/processed/distress_keywords.txt`) or the distress classifier. Each sentence is also checked on its own, so distress at the end of a normal question is still caught. If it fires, the bot escalates and gives no FAQ answer.
3. Greetings, thanks, acknowledgements ("OK", "got it") and explicit advisor requests get short replies.
4. Broad registration questions ("How do I register?") get a clarifying question.
5. The text is cleaned by `src/preprocessing.py`, then the intent classifier (DistilBERT with a PyTorch head) picks one of 26 targets: the 25 FAQ intents or `out_of_scope`. For an FAQ intent, the bot returns the official answer from `data/processed/faq_kb.csv` with its source.
6. If the prediction is `out_of_scope`, or the classifier's confidence is below 0.5, the bot says it cannot answer instead of guessing and points to an advisor.

### Troubleshooting

| Problem | Fix |
|---|---|
| `python` opens the Microsoft Store or is not found | Create the environment with `py -3.12 -m venv .venv` |
| The page says Offline | Check the terminal running `python app.py` is still open and shows no error |
| Error that a model file is missing | Run the two training commands above |
| `Address already in use` | Another program uses port 5000: close it, or run `python app.py --port 5001` |
| `evaluate.py` cannot connect | Start `python app.py` first, in another terminal |

### Known limitations

- Questions outside the FAQ are declined 4 times out of 6 in testing; the rest get the closest FAQ (with its source link). A few clear FAQ questions are also declined. See [evaluation_report.md](evaluation_report.md).
- FAQ content is from Winter 2024.
- Tested with 70 questions written by the team, not with real student messages; those questions also guided the data refinement.
- Runs locally over http; a real deployment would need HTTPS and hosting.

---

## Appendix. Keyword-only preview (Eche's baseline)

Eche's lightweight preview runs the same chat page without the trained models, using keyword matching. It is kept as the baseline the trained models are compared against.

```bash
python preview_ui.py
```

Open http://127.0.0.1:8010/ . For a phone: `python preview_ui.py --host 0.0.0.0 --port 8011`. It does not need PyTorch, but it catches far less distress (4 of 12 in testing) and should not be used as the real system. See [eche/ECHE_HANDOFF.md](eche/ECHE_HANDOFF.md).
