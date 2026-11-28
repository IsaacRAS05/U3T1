"""Summarize evaluated slice scores and locate real misses for manual diagnosis."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
from bench.score import read, write

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "bench/results"


def main():
    rows = read(OUT/"per_query.csv")
    queries = {q["query_id"]:q for q in read(ROOT/"bench/queries.csv")}
    groups=defaultdict(list)
    scores={}
    for row in rows:
        qid=row["query_id"]
        for dim in ("length_bucket","qtype","lang"):
            groups[row["config"],dim,queries[qid][dim]].append(float(row["ndcg@10"]))
        scores[row["config"],qid]=float(row["ndcg@10"])
    write(OUT/"slices.csv",[dict(config=c,dimension=d,slice=s,n=len(values),ndcg_at_10=mean(values))
                            for (c,d,s),values in sorted(groups.items())])
    write(OUT/"e5_wrong_cost.csv",[dict(query_id=q,config=k,
        ndcg_at_10_loss=scores["e5",q]-scores[k,q])
        for k,q in scores if k in ("e5_noprefix","e5_swapped")])
    failures=sorted([row for row in rows if float(row["mrr@10"])<0.5],
                    key=lambda r:float(r["mrr@10"]))
    if failures:
        write(OUT/"failure_candidates.csv",failures)


if __name__=="__main__":
    main()
