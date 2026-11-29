"""Prefetch the pinned baseline encoders into the service or host cache."""
import os
from pathlib import Path

from huggingface_hub import snapshot_download
from app.embedding.encoder import REGISTRY


def main():
    cache = Path(os.getenv("HF_HOME", ".cache/huggingface")) / "hub"
    for key in ("sym", "e5"):
        repo, revision, _ = REGISTRY[key]
        path = snapshot_download(
            repo, revision=revision, cache_dir=cache,
            allow_patterns=["*.json", "*.txt", "*.model", "model.safetensors", "README.md"],
            ignore_patterns=["onnx/*", "openvino/*", "onnx_*/*"], max_workers=2,
        )
        print(key, revision, path)


if __name__ == "__main__":
    main()
