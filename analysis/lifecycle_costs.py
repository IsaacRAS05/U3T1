"""Measure registry updates and cascading SQL deletes on a transaction-local document copy."""
import json
import statistics
from pathlib import Path
from uuid import uuid4
from sqlalchemy import text
from app.database import engine
from app.embedding.encoder import REGISTRY


def measure(conn, sql, doc):
    plan = conn.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql), {"id":doc}).scalar_one()[0]
    return plan


def main():
    samples = {"deactivate":[], "reactivate":[], "delete":[]}
    with engine.connect() as conn, conn.begin():
        source = conn.execute(text("""SELECT document_id FROM chunks GROUP BY document_id
                                      ORDER BY count(*) DESC LIMIT 1""")).scalar_one()
        for _ in range(20):
            scratch = uuid4()
            with conn.begin_nested() as trial:
                conn.execute(text("""INSERT INTO document_jobs
                    (id,filename,mime_type,file_key,status,is_active,stage)
                    VALUES (:id,'measurement.txt','text/plain',:key,'COMPLETED',true,'INDEXED')"""),
                    {"id":scratch,"key":str(scratch)})
                conn.execute(text("""INSERT INTO chunks(document_id,chunk_uid,chunk_index,char_start,char_end,text)
                    SELECT :dst,chunk_uid,chunk_index,char_start,char_end,text FROM chunks WHERE document_id=:src"""),
                    {"src":source,"dst":scratch})
                for key in REGISTRY:
                    conn.execute(text(f"""INSERT INTO embeddings_{key}(chunk_id,embedding)
                        SELECT dst.id,e.embedding FROM chunks src JOIN chunks dst
                        ON src.chunk_index=dst.chunk_index JOIN embeddings_{key} e ON e.chunk_id=src.id
                        WHERE src.document_id=:src AND dst.document_id=:dst"""),{"src":source,"dst":scratch})
                for name,sql in [("deactivate","UPDATE document_jobs SET is_active=false WHERE id=:id"),
                                 ("reactivate","UPDATE document_jobs SET is_active=true WHERE id=:id"),
                                 ("delete","DELETE FROM document_jobs WHERE id=:id")]:
                    samples[name].append(measure(conn,sql,scratch))
                trial.rollback()
    result = {name:dict(median_ms=statistics.median(p["Execution Time"] for p in plans),samples=plans)
              for name,plans in samples.items()}
    result["scope"]="SQL execution on copies of the largest document; excludes HTTP and object storage"
    Path("analysis/out/lifecycle_costs.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()
