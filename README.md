# AI-Enhanced Self-Service Portal for Student Affairs

A proof-of-concept chatbot that answers routine Student Affairs questions from Conestoga College's official FAQs and hands any student who shows signs of distress to a Student Success Advisor (SSA).

Final project for **CSCN8010 – Foundations of Machine Learning Frameworks**, Conestoga College, Fall 2026.

## Team

| Member  | Role                              |
|---------|-----------------------------------|
| Sultan  | Technical lead and integrator: models, Flask API, integration |
| Eche    | UI/UX design: web chat interface and presentation visuals |
| John    | Knowledge base and data: FAQ dataset, training data, preprocessing |
| Antonio | Safety, testing and documentation: distress data, evaluation, README and user manual |

## Current working preview — Eche’s UI

Updated 11 December 2026. Run `python3 preview_ui.py` and open http://127.0.0.1:8010/ . This uses Python’s standard library and the existing FAQ CSVs; it needs no API key. For phone testing on the same Wi-Fi, use `python3 preview_ui.py --host 0.0.0.0 --port 8011` and your laptop’s LAN IP.

The current UI includes API availability, progressive responses, Stop, Copy, timestamps, responsive bubbles and a fixed composer/footer. The local service uses lexical matching against 25 dated FAQ entries. It is **not the trained DistilBERT/PyTorch pipeline**. See [Eche’s handoff](documentation/eche/ECHE_HANDOFF.md) for screenshots, tests and remaining integration work.

## Planned team pipeline

Every message goes through one pipeline, and the distress check always runs before any answer is given.

1. **Ask**: the student types a question in the web chat page, which sends it to the Flask API.
2. **Understand**: the text is cleaned, then encoded with DistilBERT embeddings.
3. **Protect**: the distress detector (keyword list plus a trained classifier) checks the message first. If distress is found, the bot shows a supportive message and an SSA booking link.
4. **Answer**: otherwise, the intent classifier and retrieval step pick the matching official FAQ answer and show it with its source.

## Repository layout

```
student-affairs-chatbot/
├── app.py                  # Entry point: starts the Flask app
├── src/
│   ├── preprocessing.py    # Text cleaning, tokenization, normalization
│   ├── inference.py        # Load models; DistilBERT embeddings; intent + distress prediction
│   ├── chatbot.py          # Response generator, FAQ retrieval and off-ramp logic
│   ├── api.py              # Flask routes (/chat) and static page serving
│   ├── train_intent.py     # Train the intent classifier (DistilBERT + PyTorch head)
│   ├── train_distress.py   # Train the distress classifier
│   └── evaluate.py         # Accuracy, F1 and confusion matrix on the test set
├── static/                 # Front end: HTML, CSS and JavaScript chat page
├── data/
│   ├── raw/                # Original FAQ PDFs (not committed, see data/raw/README.md)
│   └── processed/          # faq_kb.csv, intent_train.csv, distress_train.csv, distress_keywords.txt
├── model/                  # Saved model weights (not committed)
├── tests/                  # Test set and unit tests
├── documentation/
│   └── user_manual.md
├── requirements.txt
└── .env.example            # Copy to .env and add your API key; never commit .env
```

## Planned Flask setup (requires team implementation)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your keys
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

The raw FAQ PDFs are not stored in this repository. Place them in `data/raw/` before running any data preparation (see `data/raw/README.md`).

## Citation

This project follows the project protocol provided by the course:

> Conestoga College. (2026). *Final Project Protocol: AI-Enhanced Self-Service Portal for Student Affairs: A Proof of Concept* [Course project brief, StudentAffairsSelfServe_FinalProjectProtocol.ipynb]. CSCN8010 Foundations of Machine Learning Frameworks, Section 1, Fall 2026.

The chatbot's knowledge base is built from these official documents:

> Conestoga College, Office of the Registrar – Student Financial Services. (2024). *Frequently Asked Questions (OSAP, Scholarships and Awards), Winter 2024* [RO_FAQ_Winter_2024.pdf].
>
> Conestoga College, Student Fees. (2023). *Student Fees Frequently Asked Questions, Winter 2024* [Student_Fees_FAQ_Winter_2024.pdf].

Pretrained model:

> Sanh, V., Debut, L., Chaumond, J., & Wolf, T. (2019). DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter. *arXiv preprint arXiv:1910.01108*.

## Disclaimer

This is a student proof of concept, not an official Conestoga College service. Answers may be out of date; always confirm with the Office of the Registrar or Student Fees. If you are in crisis, contact a Student Success Advisor or emergency services.
