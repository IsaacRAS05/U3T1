import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import engine, Base, SessionLocal
from sqlalchemy import text
from app.routers import documents, retrieval
from app.embedding.encoder import REGISTRY
from app.routers.documents import reconcile_stale_jobs

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
INDEX_FILE = os.path.join(STATIC_DIR, "index.html")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Initialize database schema
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(bind=conn)
        conn.execute(text("""ALTER TABLE document_jobs
            ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE,
            ADD COLUMN IF NOT EXISTS stage VARCHAR NOT NULL DEFAULT 'QUEUED',
            ADD COLUMN IF NOT EXISTS lease UUID,
            ADD COLUMN IF NOT EXISTS heartbeat_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS priority VARCHAR NOT NULL DEFAULT 'normal',
            ADD COLUMN IF NOT EXISTS generation INTEGER NOT NULL DEFAULT 0,
            ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS attempts INTEGER NOT NULL DEFAULT 0"""))

        conn.execute(text("""CREATE TABLE IF NOT EXISTS chunks(
            id BIGSERIAL PRIMARY KEY, document_id UUID NOT NULL REFERENCES document_jobs(id) ON DELETE CASCADE,
            chunk_uid TEXT NOT NULL, chunk_index INTEGER NOT NULL, char_start INTEGER NOT NULL,
            char_end INTEGER NOT NULL, text TEXT NOT NULL, UNIQUE(document_id, chunk_index))"""))
        for key, (_, _, dim) in REGISTRY.items():
            conn.execute(text(f"""CREATE TABLE IF NOT EXISTS embeddings_{key}(
                chunk_id BIGINT PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
                embedding vector({dim}) NOT NULL)"""))
        conn.execute(text("""UPDATE document_jobs SET status='QUEUED', stage='QUEUED',
            updated_at=now() - interval '1 day' WHERE status='COMPLETED' AND stage='QUEUED'"""))

    # 2. Watchdog reconciliation: recover jobs interrupted by previous stack/worker crash
    db = SessionLocal()
    try:
        reconciled = reconcile_stale_jobs(db, threshold_minutes=5)
        if reconciled > 0:
            print(f"[Watchdog] Startup reconciliation: reconciled {reconciled} stale jobs.")
    except Exception as err:
        print(f"[Watchdog] Startup reconciliation warning: {err}")
    finally:
        db.close()

    yield


app = FastAPI(
    title="Document Intelligence Service",
    description="Asynchronous document ingestion, claim-check storage, and text extraction pipeline",
    version="1.0.0",
    lifespan=lifespan,
)

# Register API endpoints
app.include_router(documents.router)
app.include_router(retrieval.router)

# Mount static files directory if available
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_ui():
    """Serves the Single-Page Web UI directly at the root URL."""
    if os.path.exists(INDEX_FILE):
        return FileResponse(INDEX_FILE)
    return {"message": "Document Intelligence API is running. Visit /docs for OpenAPI specs."}


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}