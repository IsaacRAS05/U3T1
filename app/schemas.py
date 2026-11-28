import uuid
from datetime import datetime
from typing import Optional, Any, List
from pydantic import BaseModel, UUID4, Field, ConfigDict
from app.models import JobStatus

class JobCreateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    job_id: uuid.UUID = Field(validation_alias="id")
    status: JobStatus
    message: str

class JobStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    job_id: uuid.UUID = Field(validation_alias="id")
    status: JobStatus
    filename: Optional[str] = None
    mime_type: Optional[str] = None
    priority: str
    attempts: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    stage: str
    is_active: bool
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

class JobResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    job_id: uuid.UUID = Field(validation_alias="id")
    status: JobStatus
    filename: Optional[str] = None
    extracted_text: Optional[str] = None
    metadata_info: Optional[dict[str, Any]] = None

class JobListResponse(BaseModel):
    jobs: List[JobStatusResponse]
    total: int

class ReconcileResponse(BaseModel):
    reconciled_count: int
    message: str