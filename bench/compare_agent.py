"""Compare direct search and a real tool-using agent on the same five questions."""
import csv
import json
import os
from pathlib import Path
from app.agent import ask
from app.database import SessionLocal
from app.search import search

ROOT = Path(__file__).resolve().parent


def main():
    queries = list(csv.DictReader((ROOT/"queries.csv").open()))
    selected = [q for q in queries if q["status"]=="APPROVED"][:5]
    if len(selected)<5:
        raise ValueError("Approve five questions before running the live comparison")
    comparisons = []
    with SessionLocal() as db:
        for q in selected:
            direct = search(db,q["text"],os.getenv("AGENT_RETRIEVAL_MODEL") or "own",5)
            answer = ask(db,q["text"])
            comparisons.append(dict(query_id=q["query_id"],question=q["text"],
                direct=[{k:r[k] for k in ("filename","chunk_index","chunk_id","text","score")} for r in direct],
                agent=answer))
    (ROOT/"results").mkdir(exist_ok=True)
    (ROOT/"results/agent_comparison.json").write_text(json.dumps(comparisons,indent=2)+"\n")


if __name__ == "__main__":
    main()
