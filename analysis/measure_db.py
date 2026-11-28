"""Measure pgvector storage and exact-search plans at three levels of selectivity."""
import argparse
import json
import statistics
from pathlib import Path

from sqlalchemy import text

from app.database import engine
from app.embedding.encoder import REGISTRY, encode_queries
from app.search import search_sql

OUT = Path(__file__).parent / "out"


def table_stats(conn, table):
    sizes = conn.execute(text("""
        SELECT pg_total_relation_size(r) AS total_bytes, pg_relation_size(r) AS heap_bytes,
               pg_indexes_size(r) AS index_bytes, pg_table_size(r)-pg_relation_size(r) AS auxiliary_bytes
        FROM (SELECT to_regclass(:table) AS r) AS relation
    """), {"table": table}).mappings().one()
    return {**sizes, "rows": conn.scalar(text(f"SELECT count(*) FROM {table}"))}


def collect_plans(conn, model, params, active):
    sql = "EXPLAIN (ANALYZE, BUFFERS, VERBOSE, FORMAT JSON) " + search_sql(model, active)
    conn.scalar(text(sql), params)
    samples = [conn.scalar(text(sql), params)[0] for _ in range(20)]
    times = sorted(sample["Execution Time"] for sample in samples)
    return {
        "median_ms": statistics.median(times),
        "p95_ms": times[18],
        "planning_median_ms": statistics.median(sample["Planning Time"] for sample in samples),
        "samples": samples,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default="How do I create a virtual environment?")
    args = parser.parse_args()
    probes = {key: dict(q=str(encode_queries(key, [args.query])[0].tolist()), k=5) for key in REGISTRY}
    tables = ["document_jobs", "chunks", *(f"embeddings_{key}" for key in REGISTRY)]
    with engine.connect() as conn, conn.begin() as transaction:
        stats = {table: table_stats(conn, table) for table in tables}
        if not stats["chunks"]["rows"]:
            raise ValueError("Index the pinned tutorial corpus first")
        active = conn.scalar(text("SELECT count(*) FROM document_jobs WHERE is_active AND status='COMPLETED'"))
        for key, (_, _, dimension) in REGISTRY.items():
            table = f"embeddings_{key}"
            row = stats[table]
            row["mean_column_bytes"] = float(conn.scalar(text(f"SELECT avg(pg_column_size(embedding)) FROM {table}")))
            row["vector_payload_bytes"] = 4 * dimension + 8
            row["computed_halfvec_payload_bytes"] = 2 * dimension + 8
        modes = {
            mode: {key: collect_plans(conn, key, probes[key], mode == "active") for key in REGISTRY}
            for mode in ("all", "active")
        }
        with conn.begin_nested() as trial:
            conn.execute(text("""
                UPDATE document_jobs SET is_active=false WHERE id IN (
                    SELECT id FROM document_jobs WHERE is_active AND status='COMPLETED'
                    ORDER BY filename, id LIMIT :count
                )
            """), {"count": active // 2})
            modes["half_active"] = {key: collect_plans(conn, key, probes[key], True) for key in REGISTRY}
            trial.rollback()
        transaction.rollback()
    OUT.mkdir(exist_ok=True)
    vector_count = sum(stats[f"embeddings_{key}"]["rows"] for key in REGISTRY)
    report = {"active_indexed_documents": active, "total_vectors": vector_count, "tables": stats}
    (OUT / "db_stats.json").write_text(json.dumps(report, indent=2) + "\n")
    columns = ["rows", "heap_bytes", "index_bytes", "auxiliary_bytes", "total_bytes",
               "mean_column_bytes", "vector_payload_bytes", "computed_halfvec_payload_bytes"]
    lines = ["# Database storage", "", f"Active indexed documents {active}. Total vectors {vector_count}.", "",
             "| Table | " + " | ".join(columns) + " |", "| --- | " + " | ".join(["---"] * len(columns)) + " |"]
    for table, row in stats.items():
        lines.append("| " + table + " | " + " | ".join(str(row.get(key, "—")) for key in columns) + " |")
    (OUT / "db_stats.md").write_text("\n".join(lines) + "\n")
    for mode, model_plans in modes.items():
        for key, plans in model_plans.items():
            (OUT / f"explain_{mode}_{key}.json").write_text(json.dumps(plans, indent=2) + "\n")
    (OUT / "explain.json").write_text(json.dumps({"query": args.query, "plans": modes}, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
