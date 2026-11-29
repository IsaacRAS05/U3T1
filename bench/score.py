"""Score saved retrieval rankings against approved queries and human judgments."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
METRICS = ("hit@1", "recall@5", "recall@10", "mrr@10", "ndcg@10")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def metrics(hits, labels):
    relevant = sum(g > 0 for g in labels.values())
    if not relevant:
        raise ValueError("Every scored query needs a relevant judgment")
    grades = [labels.get(h["chunk_uid"], 0) for h in hits]
    first = next((i for i,g in enumerate(grades,1) if g), None)
    def dcg(seq):
        return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(seq[:10]))
    return dict(zip(METRICS, [float(bool(grades[0])),sum(g>0 for g in grades[:5])/relevant,
        sum(g>0 for g in grades[:10])/relevant,1/first if first else 0,
        dcg(grades)/dcg(sorted(labels.values(),reverse=True))], strict=True))


def main(root=None, *, provisional=False):
    root = ROOT if root is None else root
    queries = {q["query_id"]: q for q in read(root/"queries.csv")
               if q["status"] == "APPROVED" and q["answerable"].lower() == "true"}
    if len(queries)<20:
        raise ValueError("At least twenty approved queries are required")
    run = json.loads((root / "results/run.json").read_text())
    published = {
        "query_sha256": root / "queries.csv",
        "chunk_sha256": root / "chunks.jsonl",
        "rankings_sha256": root / "results/rankings.csv",
        "judging_sheet_sha256": root / run["judging_sheet"],
    }
    for key, path in published.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != run[key]:
            raise ValueError(f"{path.name} changed. Rebuild the benchmark pool.")
    agreement = json.loads((root / "results/judging.json").read_text())
    if provisional != (agreement.get("label_source") == "provisional_rubric"):
        raise ValueError("Provisional judgments require the isolated provisional scorer")
    if agreement["judging_sheet_sha256"] != run["judging_sheet_sha256"]:
        raise ValueError("The judgments belong to a different pool")
    if agreement["qrels_sha256"] != hashlib.sha256((root / "qrels.csv").read_bytes()).hexdigest():
        raise ValueError("The resolved judgment file changed. Rerun the merge.")
    labels = defaultdict(dict)
    for row in read(root/"qrels.csv"):
        grade = int(row["relevance"])
        if grade not in (0,1,2) or row["chunk_uid"] in labels[row["query_id"]]:
            raise ValueError("Duplicate or invalid judgment")
        labels[row["query_id"]][row["chunk_uid"]] = grade
    groups = defaultdict(list)
    for r in read(root/"results/rankings.csv"):
        groups[r["config"],r["query_id"]].append(r)
    rows = []
    summary = []
    for config in ("own","sym","e5","e5_noprefix","e5_swapped"):
        subset = []
        for qid,q in queries.items():
            hits = sorted(groups[config,qid],key=lambda h:int(h["rank"]))
            if not hits:
                raise ValueError(f"Missing rankings for {config} / {qid}")
            scores = metrics(hits,labels[qid])
            subset.append(scores)
            ranks = [int(hit["rank"]) for hit in hits if labels[qid].get(hit["chunk_uid"], 0) > 0]
            rows.append(dict(config=config, query_id=qid, length_bucket=q["length_bucket"],
                             lang=q["lang"], qtype=q["qtype"], **scores,
                             first_rel_rank=ranks[0] if ranks else "", relevant_ranks=" ".join(map(str, ranks)),
                             top1_score=hits[0]["score"]))
        result = {m:float(np.mean([s[m] for s in subset])) for m in METRICS}
        values = np.array([s["ndcg@10"] for s in subset])
        boot = np.random.default_rng(901).choice(values,(10000,len(values))).mean(axis=1)
        low,high = np.quantile(boot,[0.025,0.975])
        summary.append(dict(config=config,**result,ndcg_ci_low=low,ndcg_ci_high=high))
    write(root/"results/per_query.csv",rows)
    write(root/"results/summary.csv",summary)
    cols = list(summary[0])
    lines = ["| "+" | ".join(cols)+" |", "| "+" | ".join(["---"]*len(cols))+" |"]
    lines.extend("| "+" | ".join(f"{v:.4f}" if isinstance(v,float) else v for v in row.values())+" |" for row in summary)
    banner = "# Provisional benchmark — automatic rubric, no human judgments\n\n" if provisional else ""
    (root/"results/summary.md").write_text(banner+"\n".join(lines)+"\n")


if __name__ == "__main__":
    main()
