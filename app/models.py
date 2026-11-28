import enum
import uuid
from sqlalchemy import Column, Boolean, String, Integer, Text, Enum, DateTime, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base

class JobStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class DocumentJob(Base):
    __tablename__ = "document_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    
    # Claim-check pattern: Store the MinIO pointer, not the binary file
    file_key = Column(String, nullable=False, unique=True)
    
    status = Column(Enum(JobStatus), default=JobStatus.QUEUED, nullable=False, index=True)
    
    # Output and Intelligence
    extracted_text = Column(Text, nullable=True)
    metadata_info = Column(JSONB, nullable=True) # Stores page count, word count, encoding
    
    # Failure handling
    error_message = Column(Text, nullable=True)
    
    # Audit timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    lease = Column(UUID(as_uuid=True))
    heartbeat_at = Column(DateTime(timezone=True))
    attempts = Column(Integer, nullable=False, server_default="0")
    stage = Column(String, nullable=False, server_default="QUEUED")
    is_active = Column(Boolean, nullable=False, server_default="true")
    priority = Column(String, nullable=False, server_default="normal")
    generation = Column(Integer, nullable=False, server_default="0")
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
