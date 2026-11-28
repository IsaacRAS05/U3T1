import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.database import get_db
from app.embedding.encoder import REGISTRY
from app.models import DocumentJob
from app.search import search
from app.storage import minio_client, BUCKET_NAME

router = APIRouter(prefix="/api/v1")


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000, pattern=r"\S")
    model: Literal["own", "sym", "e5"] = "own"
    k: int = Field(5, ge=1, le=100)


@router.get("/models")
def models():
    return [dict(key=k, name=v[0], revision=v[1], dimension=v[2]) for k, v in REGISTRY.items()]


@router.post("/search")
def retrieve(request: SearchRequest, db: Session = Depends(get_db)):
    return {"results": search(db, request.query, request.model, request.k)}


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
    minio_client.remove_object(BUCKET_NAME, job.file_key)
    db.delete(job)
    db.commit()


class AgentRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000, pattern=r"\S")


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
    return {**counts, "chunks": db.scalar(text("SELECT count(*) FROM chunks")),
            "vectors": {key:db.scalar(text(f"SELECT count(*) FROM embeddings_{key}")) for key in REGISTRY}}
