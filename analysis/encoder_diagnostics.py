"""Measure tokenizer fragmentation and cosine score distributions on the frozen English corpus."""
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, pstdev

from app.embedding.encoder import REGISTRY, tokenizer

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "analysis/out/corpus_manifest.json").read_text())
    words = Counter(word for doc in manifest["documents"] for word in
                    (ROOT / "corpus/python-tutorial" / doc["filename"]).read_text().split())
    assert words.total() == sum(doc["words"] for doc in manifest["documents"])
    samples = list(words)
    report = {"language": manifest["language"], "word_occurrences": words.total(),
              "method": "Tokenize isolated whitespace words without special tokens or model prefixes."}
    report["tokenizers"] = {}
    for model in REGISTRY:
        total_tokens, fragmented = 0, 0
        tok = tokenizer(model)
        for offset in range(0, len(samples), 512):
            batch = samples[offset:offset + 512]
            for word, tokens in zip(batch, tok(batch, add_special_tokens=False)["input_ids"], strict=True):
                total_tokens += words[word] * len(tokens)
                if len(tokens) >= 3:
                    fragmented += words[word]
        report["tokenizers"][model] = {"pieces_per_word": total_tokens / words.total(),
                                       "share_with_three_or_more_pieces": fragmented / words.total()}
    with (ROOT / "bench/results/rankings.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    report["scores"] = {}
    for model in REGISTRY:
        model_rows = [r for r in rows if r["config"] == model]
        first, tenth = ({r["query_id"]: float(r["score"]) for r in model_rows if int(r["rank"]) == rank}
                        for rank in (1, 10))
        assert first and first.keys() == tenth.keys()
        report["scores"][model] = {"queries": len(first), "mean_top1": mean(first.values()),
                                   "stddev_top1": pstdev(first.values()),
                                   "mean_top1_minus_top10": mean(first[q] - tenth[q] for q in first)}
    output = json.dumps(report, indent=2) + "\n"
    (ROOT / "analysis/out/encoder_diagnostics.json").write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
