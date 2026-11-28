"""Merge two independent judgment sheets for the recorded benchmark pool."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PASSAGE_FIELDS = ("query", "filename", "chunk_index", "text")


def read_sheet(path, *, blank=False):
    with path.open(newline="", encoding="utf-8") as stream:
        passages, labels = {}, {}
        for row in csv.DictReader(stream):
            pair = (row["query_id"], row["chunk_uid"])
            if pair in labels or row["relevance"] not in (("",) if blank else ("0", "1", "2")):
                raise ValueError(f"Missing, duplicate or invalid judgment in {path} at {pair}")
            passages[pair] = tuple(row[field] for field in PASSAGE_FIELDS)
            labels[pair] = row["relevance"]
    return passages, labels


def resolutions(path):
    if path is None:
        return {}
    with path.open(newline="", encoding="utf-8") as stream:
        decisions = {}
        for row in csv.DictReader(stream):
            key = (row["query_id"], row["chunk_uid"])
            if key in decisions or row["relevance"] not in ("0", "1", "2"):
                raise ValueError(f"Duplicate or invalid resolution for {key}")
            decisions[key] = row["relevance"]
    return decisions


def dump(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerows(rows)


def agreement(first, second):
    count = len(first)
    observed = sum(first[key] == second[key] for key in first) / count
    labels_a, labels_b = Counter(first.values()), Counter(second.values())
    expected = sum(labels_a[k] * labels_b[k] for k in ("0", "1", "2")) / count ** 2
    return observed, (observed - expected) / (1 - expected) if expected < 1 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("judge_a", type=Path)
    parser.add_argument("judge_b", type=Path)
    parser.add_argument("--name-a", required=True)
    parser.add_argument("--name-b", required=True)
    parser.add_argument("--resolutions", type=Path)
    args = parser.parse_args()
    if args.name_a.strip().casefold() == args.name_b.strip().casefold():
        parser.error("Provide two different judges")
    run = json.loads((ROOT / "results/run.json").read_text())
    pool = ROOT / run["judging_sheet"]
    pool_hash = hashlib.sha256(pool.read_bytes()).hexdigest()
    if pool_hash != run["judging_sheet_sha256"]:
        raise ValueError("Judging pool changed. Rebuild it before merging.")
    expected, _ = read_sheet(pool, blank=True)
    passages_a, a = read_sheet(args.judge_a)
    passages_b, b = read_sheet(args.judge_b)
    if not expected or passages_a != expected or passages_b != expected:
        raise ValueError("Both judges must label unchanged copies of the recorded pool")

    conflicts = sorted(key for key in a if a[key] != b[key])
    dump(ROOT / "disagreements.csv",
         [("query_id", "chunk_uid", "judge_a", "judge_b", "relevance"),
          *((*key, a[key], b[key], "") for key in conflicts)])
    decisions = resolutions(args.resolutions)
    if set(conflicts) != decisions.keys():
        raise ValueError(f"Resolve the {len(conflicts)} rows in disagreements.csv")

    target = ROOT / "qrels.csv"
    dump(target, [
        ("query_id", "chunk_uid", "relevance", "judge_a", "judge_b", "resolution"),
        *((*key, decisions.get(key, a[key]), a[key], b[key],
           "discussed" if key in decisions else "agree") for key in sorted(a)),
    ])
    observed, kappa = agreement(a, b)
    info = {
        "judges": [args.name_a, args.name_b],
        "judgments_per_judge": len(a),
        "disagreements": len(conflicts),
        "observed_agreement": observed,
        "cohens_kappa": kappa,
        "judging_sheet_sha256": pool_hash,
        "qrels_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }
    (ROOT / "results/judging.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
