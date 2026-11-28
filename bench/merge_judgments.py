"""Merge independent blinded judgment sheets, requiring an explicit decision on each difference."""
import argparse
import csv
from pathlib import Path


def load(path):
    with path.open(newline="") as f:
        labels={}
        for r in csv.DictReader(f):
            key=(r["query_id"],r["chunk_uid"])
            if key in labels or r["relevance"] not in ("0","1","2"):
                raise ValueError(f"Missing, duplicate or invalid judgment in {path} at {key}")
            labels[key]=r["relevance"]
    return labels


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("judge_a",type=Path)
    parser.add_argument("judge_b",type=Path)
    parser.add_argument("--resolutions",type=Path)
    args=parser.parse_args()
    a,b=load(args.judge_a),load(args.judge_b)
    decisions=load(args.resolutions) if args.resolutions else {}
    if not a or a.keys()!=b.keys():
        raise ValueError("Each judge must score the same nonempty pool")
    conflicts={k for k in a if a[k]!=b[k]}
    if conflicts!=decisions.keys():
        raise ValueError(f"Supply one resolution for each of {len(conflicts)} disagreements")
    target=Path(__file__).with_name("qrels.csv")
    with target.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["query_id","chunk_uid","relevance","judge_a","judge_b","resolution"])
        for k in sorted(a):
            w.writerow([*k,decisions.get(k,a[k]),a[k],b[k],"discussed" if k in conflicts else "agree"])
    print(len(a),"judgments per judge;",len(conflicts),"resolved differences")


if __name__=="__main__":
    main()
