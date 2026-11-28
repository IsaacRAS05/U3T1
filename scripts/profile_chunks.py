"""Measure one fixed chunking strategy against the exact tutorial snapshot."""
import hashlib
import json
from pathlib import Path
from statistics import median
from app.chunking import chunks
from app.embedding.encoder import REGISTRY, count_tokens

root = Path(__file__).resolve().parents[1]
rows = []
characters = []
words = []
max_tokens = dict.fromkeys(REGISTRY, 0)
for path in sorted((root / "corpus/python-tutorial").glob("*.txt")):
    text = path.read_text()
    digest = hashlib.sha256(text.encode()).hexdigest()
    chapter = list(chunks(text, digest))
    for i, item in enumerate(chapter):
        assert text[item["char_start"]:item["char_end"]] == item["text"] and item["chunk_index"] == i
        characters.append(len(item["text"]))
        words.append(len(item["text"].split()))
        for key in REGISTRY:
            length = count_tokens(key, item["text"])
            assert length <= 112
            max_tokens[key] = max(max_tokens[key], length)
    rows.append(dict(filename=path.name, chunks=len(chapter)))
summary = dict(chapters=rows, chunks=len(words), median_characters=median(characters),
               median_words=median(words), max_document_tokens=max_tokens)
(root / "analysis/out/chunk_profile.json").write_text(json.dumps(summary, indent=2) + "\n")
print(summary)
