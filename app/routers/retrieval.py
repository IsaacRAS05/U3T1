import logging
import uuid
from time import perf_counter
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.embedding.encoder import PREFIXES, REGISTRY
from app.models import DocumentJob
from app.search import search
from app.storage import minio_client, BUCKET_NAME

router = APIRouter(prefix="/api/v1")


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    model: Literal["own", "sym", "e5"] = "own"
    k: int = Field(5, ge=1, le=50)


@router.get("/models")
def models():
    return [
        dict(key=key, name=name, revision=revision, dimension=dimension,
             query_prefix=PREFIXES[key][0], passage_prefix=PREFIXES[key][1])
        for key, (name, revision, dimension) in REGISTRY.items()
    ]


@router.post("/search")
def retrieve(request: SearchRequest, db: Session = Depends(get_db)):
    start = perf_counter()
    timings = {}
    rows = search(db, request.query, request.model, request.k, timings=timings)
    return {"model": request.model, "k": request.k, "latency_ms": (perf_counter() - start) * 1000,
            **timings, "results": [dict(row, rank=rank) for rank, row in enumerate(rows, 1)]}


def locked_job(db, job_id):
    job = db.query(DocumentJob).filter_by(id=job_id).with_for_update().one_or_none()
    if job is None:
        raise HTTPException(404, "Document does not exist")
    return job


@router.post("/documents/{job_id}/activate")
def activate(job_id: uuid.UUID, db: Session = Depends(get_db)):
    locked_job(db, job_id).is_active = True
    db.commit()
    return {"is_active": True}


@router.post("/documents/{job_id}/deactivate")
def deactivate(job_id: uuid.UUID, db: Session = Depends(get_db)):
    locked_job(db, job_id).is_active = False
    db.commit()
    return {"is_active": False}


@router.delete("/documents/{job_id}", status_code=204)
def delete(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = locked_job(db, job_id)
    file_key = job.file_key
    db.delete(job)
    db.commit()
    try:
        minio_client.remove_object(BUCKET_NAME, file_key)
    except Exception:
        logging.exception("Document %s was deleted but MinIO object %s remains", job_id, file_key)
        raise HTTPException(502, "Document deleted from the index. Object storage cleanup failed.")


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000, pattern=r"\S")


@router.get("/agent/settings")
def agent_settings():
    from app.agent import settings
    return settings()


@router.post("/agent/ask")
def agent_answer(request: AgentRequest, db: Session = Depends(get_db)):
    from app.agent import ask
    try:
        return ask(db, request.question)
    except ValueError as error:
        raise HTTPException(503, str(error)) from error


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    from sqlalchemy import text
    counts = db.execute(text("""SELECT count(*) AS documents,
        count(*) FILTER (WHERE is_active) AS active_documents FROM document_jobs""")).mappings().one()
    tables = ["document_jobs", "chunks", *(f"embeddings_{key}" for key in REGISTRY)]
    return {
        **counts,
        "inactive_documents": counts["documents"] - counts["active_documents"],
        "chunks": db.scalar(text("SELECT count(*) FROM chunks")),
        "vectors": {key: db.scalar(text(f"SELECT count(*) FROM embeddings_{key}")) for key in REGISTRY},
        "table_bytes": {table: db.scalar(text("SELECT pg_total_relation_size(to_regclass(:table))"),
                                         {"table": table}) for table in tables},
    }
