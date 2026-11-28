import uuid

from sqlalchemy import text
from typing import Literal
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DocumentJob, JobStatus
from app.schemas import (
    ChunkPage,
    JobCreateResponse,
    JobStatusResponse,
    JobResultResponse,
    JobListResponse,
    ReconcileResponse,
)
from app.storage import upload_to_minio, minio_client, BUCKET_NAME
from app.queue import dispatch
from app.reaper import reconcile

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

ALLOWED_MIME_TYPES = [
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "text/plain",
]
MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB Limit


def safe_filename(filename):
    basename = (filename or "").replace(chr(92), "/").rsplit("/", 1)[-1]
    return "".join(char for char in basename if char.isprintable()).strip()[:255] or "unknown"



def reconcile_stale_jobs(db: Session, threshold_minutes: int = 5) -> int:
    return reconcile(db, threshold_minutes * 60)


# --- Part 1: Ingestion ---
@router.post("/upload", response_model=JobCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    file: UploadFile = File(...),
    priority: Literal["high", "normal", "low"] = Form("normal"),
    db: Session = Depends(get_db),
):
    # 1. Reject unsupported formats
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format: '{file.content_type}'. Allowed formats: PDF, PNG, JPG/JPEG, TXT.",
        )

    # 2. Enforce upload limits
    file_bytes = await file.read(MAX_FILE_SIZE + 1)
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail=f"File size exceeds limit of {MAX_FILE_SIZE // (1024 * 1024)}MB")
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes)")

    # 3. Claim-check pattern: Upload payload to MinIO
    file_key = str(uuid.uuid4())
    upload_to_minio(file_key, file_bytes, file.content_type)

    # 4. Store initial DB tracking record
    job = DocumentJob(
        filename=safe_filename(file.filename),
        mime_type=file.content_type,
        file_key=file_key,
        priority=priority,
        status=JobStatus.QUEUED,
        metadata_info={"priority": priority, "file_size_bytes": len(file_bytes)},
    )
    db.add(job)
    try:
        db.commit()
    except Exception:
        db.rollback()
        minio_client.remove_object(BUCKET_NAME, file_key)
        raise
    db.refresh(job)

    # 5. Send claim-check reference (job_id) to async queue
    sent = dispatch(job.id, priority)
    message = f"Document queued with '{priority}' priority."
    if not sent:
        message = "Document stored. The broker is unavailable and publication will be retried."
    return JobCreateResponse(job_id=job.id, status=job.status, message=message)


# --- Part 2 & 6: Job Tracking & History ---
@router.get("", response_model=JobListResponse)
def list_documents(
    limit: int = Query(20, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: JobStatus | None = None,
    active: bool | None = None,
    q: str | None = Query(None, max_length=255),
    db: Session = Depends(get_db),
):
    query = db.query(DocumentJob)
    if status is not None:
        query = query.filter(DocumentJob.status == status)
    if active is not None:
        query = query.filter(DocumentJob.is_active == active)
    if q:
        query = query.filter(DocumentJob.filename.icontains(q, autoescape=True))
    total = query.count()
    jobs = (
        query.order_by(DocumentJob.created_at.desc(), DocumentJob.id)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return JobListResponse(jobs=jobs, total=total)


@router.get("/{job_id}/status", response_model=JobStatusResponse)
def get_job_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.query(DocumentJob).filter(DocumentJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/chunks", response_model=ChunkPage)
def list_chunks(
    job_id: uuid.UUID,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if db.get(DocumentJob, job_id) is None:
        raise HTTPException(404, "Document does not exist")
    total = db.scalar(text("SELECT count(*) FROM chunks WHERE document_id=:id"), {"id": job_id})
    rows = db.execute(text("""
        SELECT id AS chunk_id, chunk_uid, chunk_index, char_start, char_end, text
        FROM chunks WHERE document_id=:id ORDER BY chunk_index LIMIT :limit OFFSET :offset
    """), {"id": job_id, "limit": limit, "offset": offset}).mappings().all()
    return {"chunks": rows, "total": total}


@router.post("/{job_id}/retry", response_model=JobCreateResponse, status_code=202)
def retry_document(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.query(DocumentJob).filter_by(id=job_id).with_for_update().one_or_none()
    if job is None:
        raise HTTPException(404, "Document does not exist")
    if job.status != JobStatus.FAILED:
        raise HTTPException(409, "Only failed documents can be retried")
    job.status = JobStatus.QUEUED
    job.stage = "QUEUED"
    job.attempts = 0
    job.generation += 1
    job.lease = job.heartbeat_at = job.started_at = job.completed_at = job.error_message = None
    priority, generation = job.priority, job.generation
    db.commit()
    dispatch(job_id, priority, generation)
    return JobCreateResponse(job_id=job_id, status=JobStatus.QUEUED, message="Document queued for retry.")


@router.get("/{job_id}/result", response_model=JobResultResponse)
def get_job_result(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = db.query(DocumentJob).filter(DocumentJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed yet. Current status: {job.status.value}. Error: {job.error_message or 'None'}",
        )
    return job


# --- Part 5: Failure Handling & Watchdog Reconciliation ---
@router.post("/watchdog/reconcile", response_model=ReconcileResponse)
def trigger_reconciliation(
    threshold_minutes: int = Query(5, ge=1, le=120),
    db: Session = Depends(get_db),
):
    reconciled_count = reconcile_stale_jobs(db, threshold_minutes=threshold_minutes)
    return ReconcileResponse(
        reconciled_count=reconciled_count,
        message=f"Watchdog reconciliation evaluated jobs older than {threshold_minutes} min. Reconciled: {reconciled_count}.",
    )