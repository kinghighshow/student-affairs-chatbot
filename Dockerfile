# Hugging Face Space (Docker SDK) for the Student Affairs chatbot demo (owner: Sultan).
#
# The trained weights (~530 MB) are not in git, so the image build trains both
# models from the committed data with fixed seeds and the pinned DistilBERT
# revision, then runs check_models: the build fails unless the models match
# the frozen reference. Setup: documentation/huggingface_space.md
FROM python:3.13-slim

# Spaces run the container as user 1000.
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/user/app/model/hf_cache
WORKDIR /home/user/app

# CPU-only PyTorch: the default Linux wheel adds several GB of CUDA libraries.
RUN pip install --no-cache-dir --user torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
COPY --chown=user requirements-space.txt .
RUN pip install --no-cache-dir --user -r requirements-space.txt

COPY --chown=user . .
RUN python -m src.train_intent \
 && python -m src.train_distress \
 && python -m src.check_models

# DistilBERT is now in the image's cache; never download it at run time.
ENV HF_HUB_OFFLINE=1
EXPOSE 7860
# One worker loads the models once; threads let /health answer during a /chat.
CMD ["gunicorn", "--bind", "0.0.0.0:7860", "--workers", "1", "--threads", "4", "--timeout", "120", "src.api:create_app()"]
