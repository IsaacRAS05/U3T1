"""Summarize evaluated slice scores and locate real misses for manual diagnosis."""
import json
import numpy as np
from collections import defaultdict
from pathlib import Path
from statistics import mean
from bench.score import read, write

ROOT = Path(__file__).resolve().parents[1]
def main(root=ROOT):
    out = root / "bench/results"
    rows = read(out/"per_query.csv")
    queries = {q["query_id"]:q for q in read(root/"bench/queries.csv")}
    groups=defaultdict(list)
    scores={}
    for row in rows:
        qid=row["query_id"]
        for dim in ("length_bucket","qtype","lang"):
            groups[row["config"],dim,queries[qid][dim]].append(float(row["ndcg@10"]))
        scores[row["config"],qid]=float(row["ndcg@10"])
    write(out/"slices.csv",[dict(config=c,dimension=d,slice=s,n=len(values),ndcg_at_10=mean(values))
                            for (c,d,s),values in sorted(groups.items())])
    write(out/"e5_wrong_cost.csv",[dict(query_id=q,config=k,
        ndcg_at_10_loss=scores["e5",q]-scores[k,q])
        for k,q in scores if k in ("e5_noprefix","e5_swapped")])
    differences = []
    for variant in ("e5_noprefix", "e5_swapped"):
        values = np.array([scores["e5", qid] - scores[variant, qid] for qid in sorted(queries)
                           if ("e5", qid) in scores])
        samples = np.random.default_rng(901).choice(values, (10000, len(values))).mean(axis=1)
        lower, upper = np.quantile(samples, (0.025, 0.975))
        differences.append(dict(config=variant, mean_loss=float(values.mean()), ci_low=float(lower),
                                ci_high=float(upper), queries_hurt=int((values > 0).sum()),
                                tied=int((values == 0).sum()), queries_helped=int((values < 0).sum())))
    write(out/"e5_wrong_summary.csv", differences)

    frozen = {row["chunk_uid"]: row for row in map(json.loads, (root/"bench/chunks.jsonl").read_text().splitlines())}
    relevant = defaultdict(dict)
    for row in read(root/"bench/qrels.csv"):
        if int(row["relevance"]) > 0:
            relevant[row["query_id"]][row["chunk_uid"]] = int(row["relevance"])
    ranked = defaultdict(list)
    for hit in read(out/"rankings.csv"):
        ranked[hit["config"], hit["query_id"]].append(hit)
    cases = []
    for (config, qid), hits in ranked.items():
        hits.sort(key=lambda row: int(row["rank"]))
        found = {row["chunk_uid"]: row for row in hits}
        missed = [{**frozen[uid], "relevance": grade, "hit": found.get(uid)}
                  for uid, grade in relevant[qid].items() if uid not in {row["chunk_uid"] for row in hits[:3]}]
        if missed:
            cases.append(dict(config=config, query_id=qid, question=queries[qid]["text"], expected=missed,
                              top_three=[{**frozen[row["chunk_uid"]], **row} for row in hits[:3]]))
    (out/"failure_candidates.json").write_text(json.dumps(cases, indent=2) + "\n")


if __name__=="__main__":
    main()
