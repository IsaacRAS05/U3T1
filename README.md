# U3T01 · From Documents to Vector Search

Upload PDF, image or text documents for asynchronous text extraction and indexing. Search active documents with one of three encoders, inspect the passages or ask the cited-answer agent. Start with the [grading walkthrough](docs/GRADING.md), [submission index](DELIVERABLES.md) and [report PDF](report/U3T01-DATA9B-Report.pdf). See also the [editable report](REPORT.md), [acceptance audit](SELF_AUDIT.md) and [benchmark protocol](bench/protocol.md).

## Run locally

For a fresh checkout, use Git, Python 3.11+, Docker Engine and Compose v2. Keep several GB free on the Docker data filesystem for the images, model cache and volumes. The three checkpoints alone total about 1.64 GB.

```sh
git clone --branch u3t01 --single-branch https://github.com/IsaacRAS05/U3T1.git
cd U3T1
cp -n .env.example .env
python3 -m scripts.prepare_own_model
docker compose up --build -d --wait
docker compose run --rm --no-deps api python -m scripts.prepare_pretrained
```

Open the [dashboard](http://127.0.0.1:8000) or [API documentation](http://127.0.0.1:8000/docs). Flower listens on port 5555, MinIO on 9000/9001, PostgreSQL on 5432 and Redis on 6379. Published ports bind to loopback. Compose preserves PostgreSQL, MinIO, Redis and Hugging Face data when you run `docker compose down`.

If a dependency logs `No space left on device`, check free space and inodes on the Docker data filesystem (`df -h` and `df -i`). Once space is available, resume with `docker compose up --no-build -d --wait --wait-timeout 180` if the image already exists. Keep the existing volumes.

The checkpoint scripts use these public, revision-pinned model repositories: [team SimSCE](https://huggingface.co/Elpapudex/SimSCE_supervised_full/tree/28285c2e67967644d8482b8b0dc95b1da23dc8fa), [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41), and [multilingual E5](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a). No Hugging Face or LLM account is needed for document ingestion and search. The team checkpoint downloads to `.cache/own-model` and the baseline checkpoints to the named Hugging Face volume. To reuse a full copy of the team checkpoint, set `OWN_MODEL_DIR` to its directory in `.env`. A weights file of a few hundred bytes is a Git LFS pointer. After the stack starts, verify the mounted checkpoint with:

```sh
mkdir -p analysis/out
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out api \
  python -m scripts.verify_own_model /models/own
```

An upload receives HTTP 202 with a job ID. The worker reports queued, parsing, chunking, embedding by model, inserting and indexed or failed. With one worker, high-priority queued jobs run before normal and low priority jobs. A running job continues to completion. The reaper republishes jobs after an expired worker lease or missed broker publication.

| Endpoint | Purpose |
| --- | --- |
| `POST /api/v1/documents/upload` | Multipart upload with optional `priority` |
| `GET /api/v1/documents` | Paginate and filter by status, activation or filename |
| `GET /api/v1/documents/{id}/status`, `/result`, `/chunks` | Status, extracted text and paginated passages |
| `POST /api/v1/documents/{id}/activate`, `/deactivate`, `/retry` | Lifecycle actions |
| `DELETE /api/v1/documents/{id}` | Remove the document, its chunks, its vectors and raw file |
| `POST /api/v1/search` | Exact cosine search with `query`, `model` and `k` |
| `GET /api/v1/models`, `/api/v1/stats` | Model metadata and index counts |
| `POST /api/v1/agent/ask`, `GET /api/v1/agent/settings` | Cited answer, trace and settings |

The agent reads `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` from the local `.env`. Set `AGENT_RETRIEVAL_MODEL` to the best interface encoder after scoring and recreate the API container. Use the [prompt](app/prompt.txt) and settings endpoint to reproduce the run.

## Verify

Run the unit suite and the API smoke check in the application image:

```sh
docker compose run --rm --no-deps api python -m unittest discover -s tests -v
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out api \
  python -m scripts.smoke_retrieval --url http://api:8000
bash scripts/fresh_clone_smoke.sh
```

With the stack running and the tutorial indexed, `node scripts/check_ui.mjs` runs a browser walkthrough with Node 22 and Google Chrome. It uploads and deletes its own fixture. To verify the live schema and storage lifecycle, run the commands below (`dimension` deliberately tests rejected migrations):

```sh
docker compose run --rm --no-deps api python -m scripts.verify_live_index dimension
docker compose run --rm --no-deps api python -m scripts.verify_live_index lifecycle
```

The disposable system checks require a host Python with `httpx`. Use a dedicated project name and six consecutive free host ports. The checks can stop the worker, restart Redis and cycle their test stack.

```sh
python3 -m scripts.check_stack priority --project u3t01-test-priority --port 18300
python3 -m scripts.check_stack recovery --project u3t01-test-recovery --port 18310
python3 -m scripts.check_stack persistence --project u3t01-test-persistence --port 18320
```

## Reproduce the benchmark

Regenerate the release-pinned corpus with `python3 -m scripts.prepare_corpus`, then index it. Keep the tutorial chapters active and deactivate any other uploads for the benchmark.

```sh
docker compose run --rm --no-deps -v ./corpus:/app/corpus:ro -v ./analysis/out:/app/analysis/out api \
  python -m scripts.ingest_corpus --url http://api:8000
docker compose run --rm --no-deps -v ./corpus:/app/corpus:ro -v ./analysis/out:/app/analysis/out api \
  python -m scripts.profile_chunks
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out:ro api \
  python -m scripts.verify_live_index manifest
```

After team approval of at least 20 answerable rows in `bench/queries.csv`, build the blind pool. Hand copies of the generated sheet to two team members. Confirm their labels and resolve disagreements before scoring.

```sh
mkdir -p .cache/benchmark
docker compose run --rm --no-deps -v ./bench:/app/bench -v ./analysis/out:/app/analysis/out:ro \
  -v ./.cache/benchmark:/app/.cache/benchmark api python -m bench.pool
python3 -m bench.merge_judgments bench/judge_a.csv bench/judge_b.csv --name-a 'Judge A' --name-b 'Judge B'
# If the merge lists differences, fill a copy of disagreements.csv and rerun with --resolutions <file>.
docker compose run --rm --no-deps -v ./bench:/app/bench api python -m bench.score
docker compose run --rm --no-deps -v ./bench:/app/bench api python -m analysis.slices
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out api python -m analysis.measure_db
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out api python -m analysis.lifecycle_costs
docker compose run --rm --no-deps -v ./bench:/app/bench api python -m bench.compare_agent
```

With the stack running, measure upload, activation, deletion and retry via `python3 -m scripts.measure_lifecycle_api` (host Python with `httpx`). The script creates and removes temporary fixtures.

The acceptance audit records which checks ran and the remaining prerequisites.

For a provisional run without judges or an LLM account, use the existing frozen pool with the commands below. The automatic rubric grades only the approved set recorded in D-016. The scripted provider calls real search and returns cited excerpts. Both write `bench/results/PROVISIONAL_*` artifacts.

```sh
docker compose run --rm --no-deps -v ./bench:/app/bench -v ./analysis/slices.py:/app/analysis/slices.py:ro api \
  python -m bench.provisional
docker compose run --rm --no-deps -v ./bench:/app/bench api python -m bench.simulate_agent
```
