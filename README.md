# AI-Enhanced Self-Service Portal for Student Affairs

A proof-of-concept chatbot that answers routine Student Affairs questions from Conestoga College's official FAQs and hands any student who shows signs of distress to a Student Success Advisor (SSA).

Final project for **CSCN8010 – Foundations of Machine Learning Frameworks**, Conestoga College, Fall 2026.

<p align="center">
  <img src="docs/images/chat-faq-answer.png" alt="The chatbot answering 'How do I pay my tuition fees?' with the official FAQ answer and its source" width="820">
  <br>
  <em>The trained chatbot answering a tuition question from the official FAQ, with the source document and page.</em>
</p>

## Screenshots

All screenshots come from the running app (`python app.py`) with the frozen trained models.

<table>
  <tr>
    <td width="50%"><img src="docs/images/chat-welcome.png" alt="Welcome screen with suggested questions"></td>
    <td width="50%"><img src="docs/images/chat-distress-escalation.png" alt="A fees question mixed with distress opens the Student Success Advisor pop-up"></td>
  </tr>
  <tr>
    <td><em>Welcome screen with suggested questions.</em></td>
    <td><em>Distress hidden inside a fees question is caught, and the Student Success Advisor pop-up opens instead of an FAQ answer.</em></td>
  </tr>
  <tr>
    <td><img src="docs/images/chat-clarification.png" alt="The bot asks a follow-up question for 'How do I register?'"></td>
    <td><img src="docs/images/chat-off-topic.png" alt="The bot declines an off-topic pizza question and points to an advisor"></td>
  </tr>
  <tr>
    <td><em>A broad question gets a follow-up question instead of a guess.</em></td>
    <td><em>An off-topic question is declined (<code>OUT_OF_SCOPE</code>) and the student is pointed to an advisor.</em></td>
  </tr>
</table>

## Team

| Member  | Role                              |
|---------|-----------------------------------|
| Sultan  | Technical lead and integrator: models, Flask API, integration |
| Eche    | UI/UX design: web chat interface and presentation visuals |
| John    | Knowledge base and data: FAQ dataset, training data, preprocessing |
| Antonio | Safety, testing and documentation: distress data, evaluation, README and user manual |

## Live demo

Try it in the browser, no install needed: **[Student AI Support on Hugging Face](https://kinghighshow-student-affairs-chatbot.hf.space)** (Space page: [huggingface.co/spaces/KingHighshow/student-affairs-chatbot](https://huggingface.co/spaces/KingHighshow/student-affairs-chatbot)). It runs the same trained models as below; the first visit after a quiet spell can take a minute or two to wake up. How it is deployed: [documentation/huggingface_space.md](documentation/huggingface_space.md).

## Run the chatbot (trained models)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
dvc repro                        # the whole pipeline, ~3-5 min on a laptop CPU; downloads DistilBERT
python app.py                    # http://127.0.0.1:5000/
```

`dvc repro` validates the data, trains both models, evaluates them on the test set and runs the pre-demo check, which must end with `READY`. The trained weights go in `model/` and are not committed (about 260 MB): DVC keeps them in its local cache and rebuilds them from the committed data, seeds and parameters. Use `python app.py --host 0.0.0.0` to test from a phone on the same Wi-Fi.

Without DVC, the same steps run by hand: `python -m src.train_intent`, `python -m src.train_distress`, `python -m src.check_models`, then `python -m src.evaluate --backend model` (or `--backend api` against the running app).

## Reproducible pipeline (DVC)

[`dvc.yaml`](dvc.yaml) orchestrates the offline lane of the architecture as six stages. `dvc repro` reruns only the stages whose code, data or parameters changed; [`dvc.lock`](dvc.lock) records the hash of every input and output of the committed run.

```
ingest ─► preprocess ─┬─► train_intent ───┬─► evaluate
                      └─► train_distress ─┴─► check_models
```

| Stage | What it does | Output |
|---|---|---|
| `ingest` (`src/ingest.py`) | Validates the CSVs in `data/processed/` (columns, labels, every `faq_id` known, no test question in training) and assembles the training tables | `data/interim/`, [`results/data/ingest_report.json`](results/data/ingest_report.json) |
| `preprocess` (`src/prepare_data.py`) | Cleans the text with the shared `clean()` and checks token lengths against the 128-token limit | `data/prepared/`, [`results/data/preprocess_report.json`](results/data/preprocess_report.json) |
| `train_intent` | Hold-out validation, then fine-tunes DistilBERT + head on all rows | `model/intent_encoder/`, `model/intent_head.pt`, [`results/metrics/intent_train.json`](results/metrics/intent_train.json) |
| `train_distress` | 5-fold CV, then trains the distress head | `model/distress_head.pt`, [`results/metrics/distress_train.json`](results/metrics/distress_train.json) |
| `evaluate` | Runs the 70-question test set through the full chatbot | [`results/evaluation/`](results/evaluation/) metrics, predictions and charts |
| `check_models` | Compares the build with the frozen reference and runs the 8 demo messages | [`results/check_models.json`](results/check_models.json) |

Hyperparameters live in [`params.yaml`](params.yaml), which DVC tracks. Useful commands: `dvc dag` (the graph), `dvc metrics show` (all metrics), `dvc params diff` (what changed). The FAQ PDFs to CSV step is John's [knowledge-base notebook](notebooks/john_knowledge_base.ipynb), because it includes a manual review of every answer, so the automated pipeline starts from the reviewed CSVs.

## Notebooks

- [**Models, system design and evaluation**](notebooks/model_and_evaluation.ipynb): why the preprocessing, models, thresholds and escalation logic are designed the way they are, a benchmark against TF-IDF and frozen DistilBERT, threshold trade-offs, a distress ablation, end-to-end results and an error analysis. Run it after `dvc repro`; its charts are also in [documentation/evaluation/notebook/](documentation/evaluation/notebook/).
- [**Knowledge base and data preparation**](notebooks/john_knowledge_base.ipynb): from the FAQ PDFs to the training datasets.

### Frozen models (14 December 2026)

The final models are frozen so anyone on the team can rebuild the exact same ones:

- **Fixed inputs:** the Dec 13 data in `data/processed/` and DistilBERT pinned to Hugging Face revision `12040acc` (`ENCODER_REVISION` in `src/inference.py`).
- **Fixed randomness:** seed 42 for Python, NumPy and PyTorch, with deterministic PyTorch kernels (`src/training_utils.py`).
- **Recorded build:** every training run writes `model/manifest.json` with the seed, settings, library versions, data hashes and validation metrics.
- **Check before use:** `python -m src.check_models` compares that manifest with the frozen reference (intent hold-out accuracy 0.8276 and macro F1 0.7582; distress CV accuracy 0.9471 and recall 0.9778) and runs the eight demo messages through the bot. It prints `READY` or what to fix.

Retraining twice with the same versions gives identical metrics. Other CPUs or library builds can differ slightly, so the check allows ±0.03.

Eche's lightweight preview (`python3 preview_ui.py`, port 8010) still works without any ML libraries. It uses keyword matching instead of the trained models, and is kept as the baseline to compare against. See [Eche's handoff](documentation/eche/ECHE_HANDOFF.md).

## Knowledge Base, Training Data and Preprocessing

The chatbot's knowledge base is constructed from two official Conestoga College FAQ documents: Student Fees and Office of the Registrar (Winter 2024).

### Dataset composition

| Dataset | Records | Purpose |
|---|---:|---|
| `faq_kb.csv` | 25 | Source-grounded FAQ questions, answers and references |
| `intent_train.csv` | 287 | Supervised FAQ classification and unsupported-query detection |

The intent training dataset contains 241 supported questions (25 canonical questions and 216 AI-assisted paraphrases) and 46 out-of-scope examples.

Each supported FAQ has a unique intent label. The classifier predicts one of 26 targets: 25 FAQ identifiers and the reserved `OUT_OF_SCOPE` target. Unsupported predictions do not retrieve a knowledge-base answer.

### Data preparation

The reproducible [knowledge-base notebook](notebooks/john_knowledge_base.ipynb) documents:

- PDF text and hyperlink extraction.
- FAQ consolidation and intent taxonomy development.
- Source-grounded answer construction.
- Synthetic training question generation.
- Duplicate detection, lexical similarity analysis and exploratory data analysis.
- Dataset refinement, validation and controlled CSV export.

The notebook preserves the original Stage 1 datasets as local reference artifacts and generates the revised production datasets separately.

### NLP preprocessing

The shared preprocessing module, `src/preprocessing.py`, normalizes apostrophes and whitespace while preserving negation, punctuation, numerical values and meaningful context.

It provides lowercase normalization and spaCy word-level tokenization for inspection. Production training and inference use the same cleaning function followed by DistilBERT's native subword tokenizer.

Ten preprocessing tests and seven unsupported-query handling tests verify the new functionality and compatibility with the existing chatbot.

### Limitations

The institutional source documents contain historical Winter 2024 information and may not reflect current policies. Training questions are predominantly synthetic rather than independently collected student inquiries.

The original 70-question evaluation dataset informed subsequent refinements and should therefore be treated as a development regression benchmark. A fresh independent evaluation is recommended before drawing conclusions about generalization.

## Results (13 December 2026)

Final numbers on Antonio's 70-question test set. Full details, charts and error analysis: [evaluation report](documentation/evaluation_report.md).

<table>
  <tr>
    <td width="42%"><img src="documentation/evaluation/escalation_confusion_matrix.png" alt="Escalation confusion matrix: 58 true negatives, 12 true positives, no errors"></td>
    <td width="58%"><img src="documentation/evaluation/intent_by_category.png" alt="Intent accuracy by category: FAQ 0.91, hard negatives 1.00, out of scope 0.67"></td>
  </tr>
  <tr>
    <td><em>Escalation confusion matrix: all 12 distress messages caught, no false alarms.</em></td>
    <td><em>Intent accuracy by test category (final Dec 13 models).</em></td>
  </tr>
</table>

| | Keyword baseline (`preview_ui.py`) | Trained models, Dec 11 | Trained models, final (Dec 13) |
|---|---|---|---|
| Distress caught (recall, 12 messages) | 4 of 12 | 12 of 12 | 12 of 12 |
| False alarms | 0 | 0 | 0 |
| In-scope FAQ questions answered correctly (52) | 0.48 | 0.96 | 0.92 |
| Off-topic questions correctly declined (6) | 5 of 6 | 1 of 6 | 4 of 6 |

The Dec 13 models add John's `OUT_OF_SCOPE` class (46 off-topic training examples), which fixed most off-topic answers at the cost of two in-scope errors. Intent classifier on unseen paraphrases (20% hold-out): accuracy 0.83, macro F1 0.76. Distress classifier alone (5-fold cross-validation): accuracy 0.95, recall 0.98.

The errors from the Dec 11 run guided the Dec 13 data changes, so the test set is now a development benchmark rather than an independent one. A fresh set of unseen questions is needed to measure how well the system generalizes.

**Why fine-tune DistilBERT?** On the same 58 unseen paraphrases, TF-IDF with logistic regression reaches 0.59 accuracy, frozen DistilBERT with a trained head 0.67, and our fine-tuned model 0.83. The [models and evaluation notebook](notebooks/model_and_evaluation.ipynb) has this benchmark, the threshold trade-offs, a distress ablation (keywords alone catch 4 of 12, the whole-message model 10, per-sentence scoring 12) and an error analysis of every wrong answer.

<p align="center">
  <img src="documentation/evaluation/notebook/intent_model_comparison.png" alt="Intent accuracy on unseen paraphrases: TF-IDF 0.59, frozen DistilBERT 0.67, fine-tuned DistilBERT 0.83" width="640">
</p>

## System architecture

<p align="center">
  <img src="docs/images/architecture.png" alt="System architecture: the offline DVC pipeline (ingest, preprocess, train intent and distress, evaluate, check) and the online message pipeline with the distress gate first" width="900">
  <br>
  <em>The offline lane is the DVC pipeline that builds and checks the models; the online lane handles every chat message. Source: <a href="docs/images/architecture.html">architecture.html</a>.</em>
</p>

Every message goes through one pipeline, and the distress check always runs before any answer is given.

1. **Ask**: the student types a question in the web chat page, which sends it to the Flask API.
2. **Understand**: the text is cleaned, then encoded with DistilBERT (mean-pooled 768-d sentence embeddings).
3. **Protect**: the distress detector checks the message first: Antonio's keyword list OR a PyTorch classifier on frozen DistilBERT embeddings (each sentence is also scored on its own, so distress mixed into an FAQ question is caught). If distress is found, the bot shows a supportive message and the Student Success advisor link.
4. **Clarify**: a broad question such as "how do I register?" gets a follow-up question (elective, course change or timetable?) instead of a guess.
5. **Answer**: otherwise, the intent classifier (DistilBERT fine-tuned with a PyTorch head; 26 classes = 25 FAQs + `OUT_OF_SCOPE`) picks the official FAQ answer and returns it with its source.
6. **Off-ramp**: if the classifier predicts `OUT_OF_SCOPE` or its confidence is below 0.5, the bot says it is not sure and points to an advisor instead of guessing.

The `/chat` API contract is in [documentation/eche/API_CONTRACT.md](documentation/eche/API_CONTRACT.md). Responses also include `intent`, `faq_id`, `confidence` and `kind` for evaluation.

## Repository layout

```
student-affairs-chatbot/
├── app.py                  # Entry point: starts the Flask app
├── dvc.yaml, dvc.lock      # DVC pipeline: ingest -> preprocess -> train -> evaluate -> check
├── params.yaml             # Training hyperparameters tracked by DVC
├── src/
│   ├── ingest.py           # DVC stage: validate the datasets and build the training tables
│   ├── prepare_data.py     # DVC stage: clean the training text, check token lengths
│   ├── params.py           # Reads params.yaml
│   ├── preprocessing.py    # Text cleaning, tokenization, normalization
│   ├── inference.py        # Load models; DistilBERT embeddings; intent + distress prediction
│   ├── chatbot.py          # Response generator, FAQ retrieval and off-ramp logic
│   ├── api.py              # Flask routes (/chat) and static page serving
│   ├── train_intent.py     # Fine-tune DistilBERT + PyTorch head for intent (25 FAQs + OUT_OF_SCOPE)
│   ├── train_distress.py   # Train the distress classifier head on frozen DistilBERT
│   ├── training_utils.py   # Seeds, the shared training loop and the model manifest
│   ├── check_models.py     # Pre-demo check against the frozen models
│   └── evaluate.py         # Accuracy, F1 and confusion matrix on the test set
├── static/                 # Front end: HTML, CSS and JavaScript chat page
├── data/
│   ├── raw/                # Original FAQ PDFs (not committed, see data/raw/README.md)
│   ├── processed/          # faq_kb.csv, intent_train.csv, distress_train.csv, distress_keywords.txt
│   └── interim/, prepared/ # Pipeline intermediates (DVC outputs, not committed)
├── notebooks/              # Knowledge-base notebook and the models + evaluation notebook
├── results/                # Pipeline metrics, predictions and charts (committed)
├── model/                  # Saved model weights and manifest.json (not committed)
├── tests/                  # Test set and unit tests
├── documentation/
│   └── user_manual.md
├── docs/images/            # Screenshots and architecture diagram used in this README
├── requirements.txt
├── Dockerfile              # Hugging Face Space: trains the models in the image, serves with gunicorn
├── requirements-space.txt  # Pinned runtime packages for the Space
├── .github/workflows/      # Uploads main to the Hugging Face Space
└── .env.example            # Optional local settings; copy to .env, never commit .env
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
