import os
import tempfile
from time import sleep
from typing import Tuple, Dict, Any
from PIL import Image, UnidentifiedImageError
import chardet
import fitz  # PyMuPDF
import pytesseract

from app.database import SessionLocal
from app.models import DocumentJob, JobStatus
from app.storage import download_from_minio

from threading import Event, Thread
from uuid import uuid4
from sqlalchemy import func
from app.queue import celery_app, dispatch
from app import indexing


class DocumentProcessingError(Exception):
    """Client/deterministic error indicating the document cannot be processed."""
    pass


def extract_text(file_path: str, mime_type: str) -> Tuple[str, Dict[str, Any]]:
    """
    Extracts text and metadata from files using native parsers (PyMuPDF, chardet)
    with Tesseract OCR fallback for scanned pages or images.
    """
    metadata: Dict[str, Any] = {}

    # --- 1. Plain Text Files ---
    if mime_type == "text/plain":
        try:
            with open(file_path, "rb") as f:
                raw = f.read()
        except OSError as e:
            raise DocumentProcessingError(f"Unable to read text file: {e}")

        if not raw:
            return "", {"format": "TXT", "encoding": "utf-8", "confidence": 1.0, "char_length": 0, "word_count": 0}

        try:
            raw.decode("utf-8")
            detection = {"encoding": "utf-8", "confidence": 1.0}
        except UnicodeDecodeError:
            detection = chardet.detect(raw)
        encoding = detection.get("encoding") or "utf-8"
        confidence = float(detection.get("confidence") or 1.0)

        try:
            text = raw.decode(encoding, errors="replace")
        except Exception:
            text = raw.decode("utf-8", errors="replace")
            encoding = "utf-8 (fallback)"

        metadata = {
            "format": "TXT",
            "encoding": encoding,
            "confidence": confidence,
            "char_length": len(text),
            "word_count": len(text.split()),
        }
        return text, metadata

    # --- 2. PDF Documents ---
    elif mime_type == "application/pdf":
        doc = None
        try:
            doc = fitz.open(file_path)
        except Exception as e:
            raise DocumentProcessingError(f"Corrupted or invalid PDF document: {e}")

        try:
            if doc.is_encrypted:
                raise DocumentProcessingError("Encrypted or password-protected PDFs are not supported")

            total_pages = len(doc)
            if total_pages == 0:
                return "", {"format": "PDF", "pages": 0, "char_length": 0, "word_count": 0, "ocr_applied": False}

            pages_text = []
            ocr_applied_pages = 0

            for page_index in range(total_pages):
                page = doc[page_index]
                page_text = page.get_text()

                # If native digital text extraction produces no usable text, fallback to Tesseract OCR
                if not page_text or not page_text.strip():
                    try:
                        pix = page.get_pixmap(dpi=150)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        ocr_result = pytesseract.image_to_string(img)
                        pages_text.append(ocr_result)
                        if ocr_result.strip():
                            ocr_applied_pages += 1
                    except Exception as ocr_err:
                        # Log OCR fallback failure and preserve any empty string
                        pages_text.append(f"[OCR Error on page {page_index + 1}: {ocr_err}]")
                else:
                    pages_text.append(page_text)

            full_text = "\n\n".join(pages_text)
            metadata = {
                "format": "PDF",
                "pages": total_pages,
                "char_length": len(full_text),
                "word_count": len(full_text.split()),
                "ocr_applied": ocr_applied_pages > 0,
                "ocr_pages_count": ocr_applied_pages,
            }
            return full_text, metadata
        finally:
            if doc is not None:
                doc.close()

    # --- 3. Raster Images (PNG, JPEG, JPG) ---
    elif mime_type in ["image/png", "image/jpeg", "image/jpg"]:
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                image_format = img.format or "IMAGE"
                text = pytesseract.image_to_string(img)
        except (UnidentifiedImageError, OSError, ValueError) as e:
            raise DocumentProcessingError(f"Invalid or corrupted image file: {e}")
        except Exception as e:
            raise DocumentProcessingError(f"Image processing error: {e}")

        metadata = {
            "format": image_format,
            "width": width,
            "height": height,
            "char_length": len(text),
            "word_count": len(text.split()),
            "ocr_applied": True,
        }
        return text, metadata

    raise DocumentProcessingError(f"Unsupported MIME type for extraction: {mime_type}")


def heartbeat(stop, job_id, lease):
    while not stop.wait(10):
        with SessionLocal.begin() as db:
            owned = db.query(DocumentJob).filter_by(id=job_id, lease=lease)
            if not owned.update({"heartbeat_at": func.now()}):
                return


@celery_app.task(name="process_document")
def process_document(job_id, generation=0):
    lease = uuid4()
    with SessionLocal.begin() as db:
        queued = db.query(DocumentJob).filter_by(id=job_id, status=JobStatus.QUEUED, generation=generation)
        if not queued.update({"status": JobStatus.PROCESSING, "stage": "PARSING", "lease": lease, "started_at": func.now(),
                              "heartbeat_at": func.now(), "attempts": DocumentJob.attempts + 1}):
            return
        job = db.get(DocumentJob, job_id)
        file_key, mime_type = job.file_key, job.mime_type
        metadata = dict(job.metadata_info or {})
        priority = job.priority
        attempt = job.attempts

    debug_delay = int(os.getenv("PIPELINE_DEBUG_SLEEP_SECONDS", "0"))

    def stage(name):
        with SessionLocal.begin() as db:
            if not db.query(DocumentJob).filter_by(id=job_id, lease=lease).update({"stage": name}):
                raise RuntimeError("Worker lease expired")
        if name == "EMBEDDING_OWN" and debug_delay > 0:
            sleep(debug_delay)

    stop = Event()
    monitor = Thread(target=heartbeat, args=(stop, job_id, lease), daemon=True)
    monitor.start()
    try:
        with tempfile.TemporaryDirectory(prefix="doc_") as directory:
            path = os.path.join(directory, "document")
            download_from_minio(file_key, path)
            text, extracted = extract_text(path, mime_type)
        if not text.strip():
            raise DocumentProcessingError("No extractable text")
        items, vectors = indexing.prepare(text, stage)
        stage("INSERTING")
        values = dict(stage="INDEXED", completed_at=func.now(), status=JobStatus.COMPLETED, extracted_text=text,
                      metadata_info={**metadata, **extracted, "chunk_count": len(items)}, error_message=None)
    except Exception as error:
        retry = attempt < 3 and not isinstance(error, DocumentProcessingError)
        values = dict(generation=generation + int(retry), stage="QUEUED" if retry else "FAILED", status=JobStatus.QUEUED if retry else JobStatus.FAILED, error_message=str(error))
    finally:
        stop.set()
        monitor.join(timeout=2)

    with SessionLocal.begin() as db:
        updated = db.query(DocumentJob).filter_by(id=job_id, lease=lease).update({**values, "lease": None})
        if updated and values["status"] == JobStatus.COMPLETED:
            indexing.insert(db, job_id, items, vectors)
    if updated and values["status"] == JobStatus.QUEUED:
        dispatch(job_id, priority, generation + 1)
