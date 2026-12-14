# Live demo on Hugging Face Spaces

The chatbot runs as a public [Hugging Face Space](https://huggingface.co/docs/hub/spaces-sdks-docker)
(Docker SDK, free CPU hardware). Anyone with the link can use it, with no account or install:

    https://<hf-username>-student-affairs-chatbot.hf.space

## How it works

- `Dockerfile` installs CPU-only PyTorch and `requirements-space.txt`, then **trains both
  models inside the image build** (`src.train_intent`, `src.train_distress`) and runs
  `src.check_models`. The weights (~530 MB) never go into git, and the build fails unless
  the models match the frozen reference (same data, DistilBERT revision and metrics).
- The container serves the same Flask app as `python app.py` (`src/api.py`) with gunicorn
  on port 7860.
- `.github/workflows/deploy-hf-space.yml` uploads the repo to the Space on every push to
  `main` (and on demand from the Actions tab). The Space then rebuilds, which takes about
  10 to 15 minutes, mostly training.

## One-time setup

1. On Hugging Face, create an access token with **Write** permission:
   Settings > Access Tokens > Create new token.
2. On GitHub, open the repo's Settings > Secrets and variables > Actions:
   - **Secrets** tab: add `HF_TOKEN` with the token.
   - **Variables** tab: add `HF_SPACE` with `<hf-username>/student-affairs-chatbot`.
3. Run the workflow: Actions > Deploy to Hugging Face Space > Run workflow (or push to `main`).
   The first run creates the Space as public.
4. Watch the build on the Space's page under **Logs**. When it shows `Running`, open the link above.

## Before a demo

Free Spaces sleep after 48 hours without visitors. Open the link a few minutes before you
share it; the first visit after a sleep takes a minute or two while the models load.
The status pill in the chat header shows **Online** once the API answers `/health`.
