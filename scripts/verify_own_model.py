"""Check the pinned U2T02 checkpoint offline and record reproducible evidence."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from app.embedding.encoder import OWN_WEIGHTS_SHA256
FILES = ("model.safetensors", "modules.json", "config.json", "model_metadata.json",
         "config_sentence_transformers.json", "sentence_bert_config.json",
         "tokenizer.json", "tokenizer_config.json", "1_Pooling/config.json")


def verify(path, report):
    report["missing_files"] = [f for f in FILES if not (path / f).is_file()]
    if report["missing_files"]:
        raise ValueError("Incomplete checkpoint")
    weights = path / FILES[0]
    report["weight_bytes"] = weights.stat().st_size
    if report["weight_bytes"] < 1024 and weights.read_bytes().startswith(b"version https://git-lfs.github.com/spec/v1"):
        raise ValueError("Git LFS pointer found in place of the checkpoint")
    with weights.open("rb") as stream:
        report["sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    if report["sha256"] != OWN_WEIGHTS_SHA256:
        raise ValueError("Checkpoint differs from the pinned weights")

    import numpy as np
    from sentence_transformers import SentenceTransformer

    report["versions"] = {name: version(name) for name in
                          ("sentence-transformers", "transformers", "torch")}
    model = SentenceTransformer(str(path.resolve()), local_files_only=True, device="cpu")
    report["modules"] = [type(module).__name__ for module in model.children()]
    report["dimension"] = model.get_embedding_dimension()
    if report["modules"] != ["Transformer", "Pooling"] or report["dimension"] != 768:
        raise ValueError("Unexpected encoder architecture")
    report["original_max_seq_length"] = model.max_seq_length
    model.max_seq_length = 128
    report["effective_max_seq_length"] = model.max_seq_length
    samples = ["The weather is lovely today.", "It's so sunny outside!",
               "He drove to the stadium.", "Canción más rápida"]
    report["spanish_wordpieces"] = model.tokenizer.tokenize(samples[-1])
    report["tokens_per_word"] = {
        lang: len(model.tokenizer.tokenize(sample)) / len(sample.split())
        for lang, sample in zip(("en", "es"), (samples[0], samples[-1]))
    }
    if model.tokenizer.tokenize(samples[-1]) != model.tokenizer.tokenize("cancion mas rapida"):
        raise ValueError("Unexpected tokenizer case or accent handling")

    raw = model.encode(samples)
    vectors = model.encode(samples, normalize_embeddings=True)
    report["raw_norms"] = np.linalg.norm(raw, axis=1).tolist()
    report["unit_norms"] = np.linalg.norm(vectors, axis=1).tolist()
    report["weather_cosines"] = (vectors[1:3] @ vectors[0]).tolist()
    report["weather_within_card_tolerance"] = bool(
        np.allclose(report["weather_cosines"], [0.83, 0.47], atol=0.05)
    )
    triples = [
        samples[:3],
        ["The shop closes at six.", "The store shuts at 6 pm.", "Ice floats on water."],
        ["A cat slept on the sofa.", "A kitten napped on the couch.", "He fixed his bike."],
    ]
    report["sanity_pairs"] = []
    for triple in triples:
        anchor, related, unrelated = model.encode(triple, normalize_embeddings=True)
        report["sanity_pairs"].append({
            "texts": triple, "related": float(anchor @ related),
            "unrelated": float(anchor @ unrelated),
            "ordered": bool(anchor @ related > anchor @ unrelated),
        })
    if np.allclose(report["raw_norms"], 1) or not np.allclose(report["unit_norms"], 1, atol=1e-4):
        raise ValueError("Unexpected normalization behavior")
    if not np.allclose(raw, model.encode(samples, prompt=""), atol=1e-5):
        raise ValueError("Default encoding differs from an empty prompt")
    if np.allclose(raw, model.encode(samples, prompt="dummy: ")):
        raise ValueError("Explicit prompt had no effect")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--output", type=Path, default=Path("analysis/out/own_model_check.json"))
    args = parser.parse_args()
    report = {"model_path": str(args.model)}
    try:
        verify(args.model, report)
        report["status"] = "PASS"
    except Exception as error:
        report.update(status="FAIL", error=f"{type(error).__name__}: {error}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
