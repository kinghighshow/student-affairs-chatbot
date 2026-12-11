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

## Run the chatbot (trained models)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.train_intent       # once, ~2-4 min on a laptop CPU; downloads DistilBERT
python -m src.train_distress     # once, ~10 s
python app.py                    # http://127.0.0.1:5000/
```

The trained weights go in `model/` and are not committed (about 260 MB), so each of us trains once locally. Use `python app.py --host 0.0.0.0` to test from a phone on the same Wi-Fi.

To evaluate the running app on Antonio's test set: `python -m src.evaluate --backend api`.

Eche's lightweight preview (`python3 preview_ui.py`, port 8010) still works without any ML libraries. It uses keyword matching instead of the trained models, and is kept as the baseline to compare against. See [Eche's handoff](documentation/eche/ECHE_HANDOFF.md).

## Results (11 December 2026)

| | Keyword baseline (`preview_ui.py`) | Trained models (`app.py`) |
|---|---|---|
| Distress recall (12 distress messages) | 0.33 | 1.00 |
| Distress precision | 1.00 | 1.00 |
| FAQ intent accuracy (52 in-scope questions) | 0.48 | 0.96 |
| Off-topic questions correctly declined (6) | 0.83 | 0.17 |

Intent classifier on unseen paraphrases during training (5-fold cross-validation): accuracy 0.83, macro F1 0.83. Distress classifier alone (5-fold): accuracy 0.95, recall 0.98.

Known gap: the intent model has no "out of scope" class, so off-topic questions (parking, Wi-Fi, library hours) get matched to the closest FAQ with high confidence. Adding out-of-scope training examples is the next data task.

## Planned team pipeline

Every message goes through one pipeline, and the distress check always runs before any answer is given.

1. **Ask**: the student types a question in the web chat page, which sends it to the Flask API.
2. **Understand**: the text is cleaned, then encoded with DistilBERT (mean-pooled 768-d sentence embeddings).
3. **Protect**: the distress detector checks the message first: Antonio's keyword list OR a PyTorch classifier on frozen DistilBERT embeddings (each sentence is also scored on its own, so distress mixed into an FAQ question is caught). If distress is found, the bot shows a supportive message and the Student Success advisor link.
4. **Answer**: otherwise, the intent classifier (DistilBERT fine-tuned with a PyTorch head, one class per FAQ) picks the official FAQ answer and returns it with its source.
5. **Off-ramp**: if the intent classifier's confidence is below 0.5, the bot says it is not sure and points to an advisor instead of guessing.

The `/chat` API contract is in [documentation/eche/API_CONTRACT.md](documentation/eche/API_CONTRACT.md). Responses also include `intent`, `faq_id`, `confidence` and `kind` for evaluation.

## Repository layout

```
student-affairs-chatbot/
├── app.py                  # Entry point: starts the Flask app
├── src/
│   ├── preprocessing.py    # Text cleaning, tokenization, normalization
│   ├── inference.py        # Load models; DistilBERT embeddings; intent + distress prediction
│   ├── chatbot.py          # Response generator, FAQ retrieval and off-ramp logic
│   ├── api.py              # Flask routes (/chat) and static page serving
│   ├── train_intent.py     # Fine-tune DistilBERT + PyTorch head for intent (one class per FAQ)
│   ├── train_distress.py   # Train the distress classifier head on frozen DistilBERT
│   ├── training_utils.py   # Seeds and the shared training loop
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
