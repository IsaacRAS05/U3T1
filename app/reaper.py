import logging
import os
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_

from app.database import SessionLocal
from app.models import DocumentJob, JobStatus
from app.queue import dispatch


def reconcile(db, stale_seconds):
    now = datetime.now(timezone.utc)
    expired = now - timedelta(seconds=stale_seconds)
    unsent = now - timedelta(seconds=int(os.getenv("REAPER_QUEUED_STALE_SECONDS", "600")))
    jobs = (db.query(DocumentJob).filter(or_(
        (DocumentJob.status == JobStatus.PROCESSING) &
        (func.coalesce(DocumentJob.heartbeat_at, DocumentJob.updated_at) < expired),
        (DocumentJob.status == JobStatus.QUEUED) & (DocumentJob.updated_at < unsent)
    )).with_for_update(skip_locked=True).all())
    pending = []
    for job in jobs:
        job.lease = None
        job.updated_at = now
        if job.attempts >= 3:
            job.stage = "FAILED"
            job.status = JobStatus.FAILED
            job.error_message = "Worker lease expired after three processing attempts."
        else:
            if job.status == JobStatus.PROCESSING:
                job.generation += 1
            job.stage = "QUEUED"
            job.status = JobStatus.QUEUED
            pending.append((job.id, job.priority, job.generation))
    db.commit()
    for job_id, priority, generation in pending:
        dispatch(job_id, priority, generation)
    return len(jobs)


if __name__ == "__main__":
    while True:
        try:
            with SessionLocal() as db:
                reconcile(db, int(os.getenv("REAPER_STALE_SECONDS", "120")))
        except Exception:
            logging.exception("Reconciliation failed")
        time.sleep(int(os.getenv("REAPER_INTERVAL_SECONDS", "30")))
