import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import SessionLocal
from app.routers import documents, retrieval
from app.routers.documents import reconcile_stale_jobs

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
INDEX_FILE = os.path.join(STATIC_DIR, "index.html")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Watchdog reconciliation: recover jobs interrupted by previous stack/worker crash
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