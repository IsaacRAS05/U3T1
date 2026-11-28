"""Measure storage and compare the same exact search with/without the active filter."""
import json
import statistics
from pathlib import Path
from sqlalchemy import text
from app.database import SessionLocal
from app.embedding.encoder import REGISTRY
from app.search import search_sql

OUT = Path(__file__).parent / "out"


def main():
    with SessionLocal() as db:
        tables = ["document_jobs", "chunks", *["embeddings_"+k for k in REGISTRY]]
        stats = {t:dict(rows=db.scalar(text(f"SELECT count(*) FROM {t}")),
                        bytes=db.scalar(text("SELECT pg_total_relation_size(to_regclass(:t))"),{"t":t}))
                 for t in tables}
        # Reuse a real embedding as the probe to isolate SQL time from encoder latency.
        probe = db.scalar(text("SELECT embedding::text FROM embeddings_own ORDER BY chunk_id LIMIT 1"))
        if probe is None:
            raise ValueError("Index at least one chapter first")
        plans = {}
        for mode in ("all", "active"):
            sql = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + search_sql("own",mode=="active")
            def run():
                return db.scalar(text(sql),dict(q=probe,k=5))[0]
            run()
            samples = [run() for _ in range(20)]
            times = sorted(s["Execution Time"] for s in samples)
            plans[mode] = dict(median_ms=statistics.median(times),p95_ms=times[18],samples=samples)
        OUT.mkdir(exist_ok=True)
        (OUT/"db_stats.json").write_text(json.dumps(stats,indent=2)+"\n")
        (OUT/"explain.json").write_text(json.dumps(plans,indent=2)+"\n")
        print(stats)


if __name__ == "__main__":
    main()
