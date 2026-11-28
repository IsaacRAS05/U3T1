"""Download pinned CPU encoder assets into a persistent local Hub cache."""
import json
from pathlib import Path

from huggingface_hub import HfApi, snapshot_download

MODELS = ("sentence-transformers/all-MiniLM-L6-v2",
          "intfloat/multilingual-e5-base")
ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "analysis/out/pretrained_revisions.json"


def main():
    revisions = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for repo in MODELS:
        if repo not in revisions:
            revisions[repo] = HfApi().model_info(repo).sha
    LOCK.write_text(json.dumps(revisions, indent=2) + "\n")
    for repo in MODELS:
        snapshot_download(repo, revision=revisions[repo], cache_dir=ROOT / ".cache/huggingface/hub",
                          allow_patterns=["*.json", "*.txt", "*.model", "model.safetensors", "README.md"],
                          ignore_patterns=["onnx/*", "openvino/*", "onnx_*/*"], max_workers=2)


if __name__ == "__main__":
    main()
