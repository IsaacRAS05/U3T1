import uuid
from typing import Literal
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DocumentJob, JobStatus
from app.schemas import (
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
        filename=file.filename or "unknown",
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
    dispatch(job.id, priority)

    return JobCreateResponse(
        job_id=job.id,
        status=job.status,
        message=f"Document successfully queued with '{priority}' priority.",
    )


# --- Part 2 & 6: Job Tracking & History ---
@router.get("", response_model=JobListResponse)
def list_documents(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.query(DocumentJob).count()
    jobs = (
        db.query(DocumentJob)
        .order_by(DocumentJob.created_at.desc())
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