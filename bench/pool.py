"""Run in the app environment after ingestion. Save blinded passages for human judging."""
import csv
import hashlib
import json
import random
from importlib.metadata import version
from pathlib import Path
import numpy as np
from sqlalchemy import text
from app.database import SessionLocal
from app.embedding.encoder import REGISTRY, encode_documents, encode_queries
from app.search import search

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
PROJECT = ROOT.parent


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    query_path = ROOT / "queries.csv"
    with query_path.open(newline="", encoding="utf-8") as stream:
        queries = [row for row in csv.DictReader(stream)
                   if row["status"] == "APPROVED" and row["answerable"].lower() == "true"]
    if len({row["query_id"] for row in queries}) != len(queries) or len(queries) < 20:
        raise ValueError("Approve at least twenty distinct answerable queries before building the pool")
    manifest = json.loads((PROJECT / "analysis/out/corpus_manifest.json").read_text())
    expected_docs = {"python-3.13.9-" + row["filename"]: row["sha256"] for row in manifest["documents"]}
    OUT.mkdir(exist_ok=True)
    rankings = []
    with SessionLocal() as db:
        db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        active_docs = db.execute(text("""
            SELECT filename, status, extracted_text FROM document_jobs WHERE is_active
        """)).mappings().all()
        if len(active_docs) != len(expected_docs) or any(
            row["status"] != "COMPLETED" or not row["extracted_text"] or
            hashlib.sha256(row["extracted_text"].encode()).hexdigest() != expected_docs.get(row["filename"])
            for row in active_docs
        ) or {row["filename"] for row in active_docs} != expected_docs.keys():
            raise ValueError("The active registry must contain exactly the indexed, release-pinned tutorial chapters")
        rows = db.execute(text("""SELECT c.chunk_uid, c.chunk_index, c.text, d.filename
            FROM chunks c JOIN document_jobs d ON d.id=c.document_id
            WHERE d.is_active AND d.status='COMPLETED' ORDER BY c.chunk_uid""")).mappings().all()
        chunks = {row["chunk_uid"]:dict(row) for row in rows}
        if not chunks or len(chunks) != len(rows):
            raise ValueError("The benchmark requires nonempty, unique chunk identifiers")
        for key in ("own", "sym", "e5"):
            for q in queries:
                results = search(db, q["text"], key, 10)
                if len(results) != 10:
                    raise ValueError(f"Incomplete top ten for {key} / {q['query_id']}")
                rankings.extend(dict(config=key, query_id=q["query_id"], rank=i,
                                     chunk_uid=r["chunk_uid"], score=r["score"]) for i,r in enumerate(results,1))
    uids = list(chunks)
    positions = {uid: idx for idx, uid in enumerate(uids)}
    frozen = "".join(json.dumps(chunks[uid], ensure_ascii=False, sort_keys=True) + "\n" for uid in uids)
    frozen_sha256 = hashlib.sha256(frozen.encode()).hexdigest()
    texts = [chunks[uid]["text"] for uid in uids]
    cache = PROJECT / ".cache/benchmark"
    cache.mkdir(parents=True, exist_ok=True)
    correct_rankings = {(r["query_id"],r["rank"]):r for r in rankings if r["config"]=="e5"}
    for key in ("e5","e5_noprefix","e5_swapped"):
        vector_path = cache / f"{key}-{REGISTRY['e5'][1]}-{frozen_sha256}.npy"
        if vector_path.exists():
            vectors = np.load(vector_path, allow_pickle=False)
        else:
            vectors = encode_documents(key, texts)
            with vector_path.with_suffix(".part").open("wb") as stream:
                np.save(stream, vectors, allow_pickle=False)
            vector_path.with_suffix(".part").replace(vector_path)
        questions = encode_queries(key, [q["text"] for q in queries])
        for q, scores in zip(queries, questions @ vectors.T, strict=True):
            for rank, idx in enumerate(np.argsort(-scores,kind="stable")[:10],1):
                if key=="e5":
                    hit = correct_rankings[q["query_id"],rank]
                    db_position = positions[hit["chunk_uid"]]
                    if (abs(hit["score"] - float(scores[db_position])) > 2e-4 or
                            abs(float(scores[db_position]) - float(scores[idx])) > 2e-4):
                        raise ValueError("In-memory E5 ranking differs from pgvector beyond the tie tolerance")
                else:
                    rankings.append(dict(config=key, query_id=q["query_id"], rank=rank,
                                         chunk_uid=uids[idx], score=float(scores[idx])))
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
    frozen_path = ROOT / "chunks.jsonl"
    frozen_path.write_text(frozen, encoding="utf-8")
    ranking_path = OUT / "rankings.csv"
    write_csv(ranking_path, rankings)
    provenance = {
        "query_sha256": hashlib.sha256(query_path.read_bytes()).hexdigest(),
        "chunk_sha256": frozen_sha256,
        "rankings_sha256": hashlib.sha256(ranking_path.read_bytes()).hexdigest(),
        "judging_sheet": sheet.name,
        "judging_sheet_sha256": hashlib.sha256(sheet.read_bytes()).hexdigest(),
        "packages": {name: version(name) for name in ("numpy", "torch", "sentence-transformers", "transformers")},
    }
    (OUT / "run.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(len(expected), "query-passage judgments per judge", sheet.name)


if __name__ == "__main__":
    main()
