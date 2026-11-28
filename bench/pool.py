"""Run in the app environment after ingestion. Save blinded passages for human judging."""
import csv
import hashlib
import json
import random
from pathlib import Path
import numpy as np
from sqlalchemy import text
from app.database import SessionLocal
from app.embedding.encoder import encode_documents, encode_queries
from app.search import search

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    queries = list(csv.DictReader((ROOT / "queries.csv").open()))
    OUT.mkdir(exist_ok=True)
    rankings = []
    with SessionLocal() as db:
        rows = db.execute(text("""SELECT c.chunk_uid, c.chunk_index, c.text, d.filename
            FROM chunks c JOIN document_jobs d ON d.id=c.document_id
            WHERE d.is_active AND d.status='COMPLETED' ORDER BY c.chunk_uid""")).mappings().all()
        chunks = {row["chunk_uid"]:dict(row) for row in rows}
        if not chunks:
            raise ValueError("Index the corpus first")
        for key in ("own", "sym", "e5"):
            for q in queries:
                results = search(db, q["text"], key, 10)
                rankings.extend(dict(config=key, query_id=q["query_id"], rank=i,
                                     chunk_uid=r["chunk_uid"], score=r["score"]) for i,r in enumerate(results,1))
    uids = list(chunks)
    texts = [chunks[uid]["text"] for uid in uids]
    correct_rankings = {(r["query_id"],r["rank"]):r for r in rankings if r["config"]=="e5"}
    for key in ("e5","e5_noprefix","e5_swapped"):
        vectors = encode_documents(key, texts)
        questions = encode_queries(key, [q["text"] for q in queries])
        for q, scores in zip(queries, questions @ vectors.T, strict=True):
            for rank, idx in enumerate(np.argsort(-scores,kind="stable")[:10],1):
                if key=="e5":
                    hit = correct_rankings[q["query_id"],rank]
                    if abs(hit["score"]-float(scores[idx])) > 2e-4:
                        raise ValueError("In-memory E5 scores differ from pgvector")
                else:
                    rankings.append(dict(config=key, query_id=q["query_id"], rank=rank,
                                         chunk_uid=uids[idx], score=float(scores[idx])))
    write_csv(OUT/"rankings.csv", rankings)
    expected = []
    rng = random.Random(901)
    for q in queries:
        pool = {r["chunk_uid"] for r in rankings if r["query_id"]==q["query_id"] and r["rank"]<=8}
        remaining = sorted(set(uids)-pool)
        pool.update(rng.sample(remaining,min(3,len(remaining))))
        pool = sorted(pool)
        rng.shuffle(pool)
        for uid in pool:
            expected.append(dict(query_id=q["query_id"],query=q["text"],**chunks[uid],relevance=""))
    # A run-specific filename protects completed judging sheets from reruns.
    fingerprint = hashlib.sha256(json.dumps(expected,sort_keys=True).encode()).hexdigest()[:12]
    sheet = ROOT / f"judging_pool_{fingerprint}.csv"
    if not sheet.exists():
        write_csv(sheet, expected)
    print(len(expected), "query-passage judgments per judge", sheet.name)


if __name__ == "__main__":
    main()
