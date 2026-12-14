"""Upload the repository to a Hugging Face Docker Space (run by the deploy workflow).

A Space reads its settings from the front matter of its README.md, so the
GitHub README is uploaded with that block added on top. Everything goes up in
one commit; files deleted from the repo are deleted from the Space, and the
Space is created on the first run.
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[2]
FRONT_MATTER = """---
title: Student AI Support
emoji: 🎓
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: Student affairs FAQ chatbot with a distress off-ramp
---

"""
# Not needed to build or run the app (docs/images stays for the README pictures).
SKIP = (".github/", "documentation/", "notebooks/", "tests/")


def main():
    space = os.environ["HF_SPACE"]
    api = HfApi(token=os.environ["HF_TOKEN"])
    api.create_repo(space, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True,
                             capture_output=True, text=True).stdout.split("\0")
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for name in filter(None, tracked):
            if not name.startswith(SKIP):
                (stage / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, stage / name)
        (stage / "README.md").write_text(FRONT_MATTER + (ROOT / "README.md").read_text(encoding="utf-8"),
                                         encoding="utf-8")
        api.upload_folder(repo_id=space, repo_type="space", folder_path=stage, delete_patterns="*",
                          commit_message=f"Deploy {os.environ.get('GITHUB_SHA', 'local')[:7]} from GitHub")
    print(f"Uploaded. The Space is rebuilding: https://huggingface.co/spaces/{space}")


if __name__ == "__main__":
    main()
