# Document Intelligence

U3T01 extends the asynchronous document pipeline with exact vector search over English Python tutorial chapters. Start the stack with `docker compose up --build -d` after configuring the model directory in `.env`. The dashboard runs at `http://127.0.0.1:8000`. PostgreSQL, Redis and MinIO retain data in named volumes.

The [assignment report](REPORT.md) contains setup instructions, model choices, corpus provenance and evaluation status. The [decision log](docs/DECISIONS.md) records project changes. The [benchmark protocol](bench/protocol.md) explains query approval and passage judging.

## Service URLs & Ports

| Service | URL / Port | Credentials / Purpose |
| :--- | :--- | :--- |
| **Web Dashboard** | [http://localhost:8000](http://localhost:8000) | Single-page UI for drag-and-drop upload, status tracking, and text inspection |
| **FastAPI Swagger Docs** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive OpenAPI documentation and test runner |
| **Celery Flower** | [http://localhost:5555](http://localhost:5555) | Real-time monitoring of Celery workers, active queues, and task throughput |
| **MinIO Console** | [http://localhost:9001](http://localhost:9001) | Object storage web console (`minioadmin` / `minioadminpassword`) |
| **MinIO S3 API** | `http://localhost:9000` | S3-compatible blob storage endpoint |
| **PostgreSQL 16 with pgvector** | `localhost:5432` | Relational database (`user` / `password` / `doc_intelligence`) |
| **Redis 7** | `localhost:6379` | Distributed task message broker |

---

## API Endpoints Summary

All document processing operations are accessed under `/api/v1/documents`:

- **`POST /api/v1/documents/upload`**  
  Accepts a file (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.txt`, max 25MB) and an optional `priority` field (`normal`, `high`, `low`). Uploads the raw binary to MinIO, records tracking state, enqueues the job pointer in Celery, and immediately returns HTTP `202 Accepted` with a `job_id`.
  ```bash
  curl -X POST "http://localhost:8000/api/v1/documents/upload" \
    -F "file=@document.pdf;type=application/pdf" \
    -F "priority=high"
  ```

- **`GET /api/v1/documents/{job_id}/status`**  
  Polls the current execution state of the document (`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`).
  ```bash
  curl -X GET "http://localhost:8000/api/v1/documents/<job_id>/status"
  ```

- **`GET /api/v1/documents/{job_id}/result`**  
  Returns the extracted plain text alongside document intelligence metadata (pages, dimensions, character/word counts, OCR audit status). Returns `400 Bad Request` if extraction is not yet complete.
  ```bash
  curl -X GET "http://localhost:8000/api/v1/documents/<job_id>/result"
  ```

---

## Project Structure

```
documentation_pipeline/
├── app/
│   ├── database.py          # PostgreSQL SQLAlchemy session & connection engine
│   ├── main.py              # FastAPI app, lifespan watchdog, and Web UI routing
│   ├── models.py            # DocumentJob SQLAlchemy ORM model with JSONB metadata
│   ├── schemas.py           # Pydantic v2 validation schemas
│   ├── storage.py           # MinIO S3 Claim-Check upload & download helpers
│   ├── worker.py            # Celery worker, queue config, PyMuPDF + Tesseract engine
│   ├── routers/
│   │   └── documents.py     # Ingestion, status, result, and watchdog endpoints
│   └── static/
│       └── index.html       # Single-Page Web Dashboard (Tailwind CSS + Polling)
├── docker-compose.yaml      # Multi-container orchestration (API, Worker, DB, Redis, MinIO, Flower)
├── dockerfile               # Python 3.11 + Tesseract OCR container image
├── requirements.txt         # System Python dependencies
├── .dockerignore            # Docker build context exclusions
├── .gitignore               # Git ignore rules
└── README.md                # Operational quickstart and service documentation
```

## Benchmark commands

Run these from the repository root after the jobs reach INDEXED. The first command creates a blind judging sheet. Review the questions and collect independent grades as described in bench/protocol.md.

```sh
docker compose run --rm -v ./bench:/app/bench api python -m bench.pool
python3 bench/merge_judgments.py bench/judge_a.csv bench/judge_b.csv --resolutions bench/resolutions.csv
docker compose run --rm -v ./bench:/app/bench api python -m bench.score
docker compose run --rm -v ./analysis:/app/analysis api python -m analysis.measure_db
docker compose run --rm -v ./bench:/app/bench api python -m bench.compare_agent
```

For the live comparison, set LLM_BASE_URL, LLM_MODEL and LLM_API_KEY in the local .env. The public corpus, model caches and .env stay outside version control.
