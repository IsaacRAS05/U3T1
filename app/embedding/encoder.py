"""CPU encoders and the query/document conventions used by every search client."""
import os
from functools import lru_cache
from pathlib import Path

REGISTRY = {
    "own": ("Elpapudex/SimSCE_supervised_full", "28285c2e67967644d8482b8b0dc95b1da23dc8fa", 768),
    "sym": ("sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41", 384),
    "e5": ("intfloat/multilingual-e5-base", "d128750597153bb5987e10b1c3493a34e5a4502a", 768),
}
PREFIXES = {"own": ("", ""), "sym": ("", ""), "e5": ("query: ", "passage: "),
            "e5_swapped": ("passage: ", "query: "), "e5_noprefix": ("", "")}


def _location(base):
    repo, revision, _ = REGISTRY[base]
    local = Path(os.getenv("OWN_MODEL_PATH", ".cache/own-model"))
    weights = local / "model.safetensors"
    if base == "own" and weights.is_file() and weights.stat().st_size > 400_000_000:
        return str(local.resolve()), {"local_files_only": True}
    hub = Path(os.getenv("HF_HOME", ".cache/huggingface")) / "hub"
    snapshot = hub / ("models--" + repo.replace("/", "--")) / "snapshots" / revision
    if (snapshot / "model.safetensors").is_file():
        return str(snapshot.resolve()), {"local_files_only": True}
    return repo, {"revision": revision}


@lru_cache(maxsize=3)
def tokenizer(base):
    from transformers import AutoTokenizer
    path, options = _location(base)
    return AutoTokenizer.from_pretrained(path, **options)


@lru_cache(maxsize=1)
def model(base):
    from sentence_transformers import SentenceTransformer
    path, options = _location(base)
    dimension = REGISTRY[base][2]
    encoder = SentenceTransformer(path, device="cpu", **options)
    if base == "own":
        encoder.max_seq_length = 128
    if encoder.get_embedding_dimension() != dimension:
        raise ValueError(f"Unexpected embedding dimension for {base}")
    return encoder


def _encode(key, texts, side):
    prefix = PREFIXES[key][side]
    inputs = [prefix + " ".join(t.split()) for t in texts]
    encoder = model(key.split("_")[0])
    return encoder.encode(inputs, prompt="", normalize_embeddings=True,
                          batch_size=int(os.getenv("EMBED_BATCH_SIZE", "8")),
                          show_progress_bar=False)


def encode_documents(key, texts):
    return _encode(key, texts, 1)


def encode_queries(key, texts):
    return _encode(key, texts, 0)


def count_tokens(key, text):
    tok = tokenizer(key.split("_")[0])
    return len(tok(PREFIXES[key][1] + " ".join(text.split()), verbose=False)["input_ids"])
