import hashlib

from sqlalchemy import text
from app.chunking import chunks
from app.embedding.encoder import REGISTRY, encode_documents


def prepare(text_content, report_stage):
    digest = hashlib.sha256(text_content.encode()).hexdigest()
    report_stage("CHUNKING")
    items = list(chunks(text_content, digest))
    vectors = {}
    for key in REGISTRY:
        report_stage("EMBEDDING_" + key.upper())
        vectors[key] = encode_documents(key, [item["text"] for item in items])
    return items, vectors


def insert(db, job_id, items, vectors):
    db.execute(text("DELETE FROM chunks WHERE document_id=:id"), {"id": job_id})
    ids = []
    for item in items:
        ids.append(db.execute(text("""INSERT INTO chunks
            (document_id,chunk_uid,chunk_index,char_start,char_end,text)
            VALUES (:doc,:chunk_uid,:chunk_index,:char_start,:char_end,:text) RETURNING id"""),
            {**item, "doc": job_id}).scalar_one())
    for key in REGISTRY:
        db.execute(text(f"INSERT INTO embeddings_{key}(chunk_id,embedding) VALUES (:id,CAST(:vec AS vector))"),
                   [dict(id=i, vec=str(v.tolist())) for i,v in zip(ids,vectors[key],strict=True)])
