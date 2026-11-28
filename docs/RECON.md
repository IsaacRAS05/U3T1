# U3T01 starting environment

The application starts from commit bf08227. It contains a FastAPI API, a Celery worker, a browser dashboard, PostgreSQL, Redis, and MinIO. Both application services referred to an uppercase Dockerfile. Their build configuration now matches the lowercase filename on disk.

## Local checkpoint

The supplied SimSCE_supervised_full checkout is at revision 28285c2e67967644d8482b8b0dc95b1da23dc8fa. Its model.safetensors file is a 134-byte Git LFS pointer. The resolved weights occupy 437951304 bytes and match SHA-256 1475ec5620dae7303a555bad9942f67b009cc7e6ff596eb79d586b0b95aeb260. The local environment selects .cache/own-model. A clone with materialized weights can use the directory in .env.example.

To repeat the checkpoint check from the repository root on this workstation:

```sh
OMP_NUM_THREADS=2 .venv/bin/python scripts/verify_own_model.py .cache/own-model
```

The verifier records its measurements in analysis/out/own_model_check.json and exits nonzero if a required check fails.

## Host and corpus

The host exposes eight CPUs, 6.2 GiB of RAM and 4.0 GiB of swap. Host Python is 3.14.4. The application Dockerfile targets Python 3.11. The docker executable and /var/run/docker.sock were absent. Container builds, startup and persistence therefore remain unverified.

The starting workspace contained zero designated corpus files. The single English text under tests/fixtures is synthetic. Corpus languages, size distribution, judgments and retrieval scores remain pending.

## Existing pipeline findings

- The upload handler stores priority in metadata and calls process_document.delay with only the job ID. The worker consumes one queue.
- Startup reconciliation and the manual endpoint mark stale processing jobs as failed. The worker lacks an atomic claim and a periodic heartbeat.
- Compose defines no data volumes for PostgreSQL, MinIO or Redis. The PostgreSQL image lacks pgvector.
- Application dependencies use open-ended minimum versions. The standalone CPU verification environment uses the checkpoint's recorded library versions.

## Verification result

The offline CPU check passed. The model loaded with a 128-token window and produced 768-dimensional vectors. All four normalized vectors had unit length. The weather paraphrase scored 0.8317 and the unrelated sentence scored 0.4701. All three sanity triples ranked the related sentence higher. These checks establish checkpoint behavior; corpus retrieval quality requires the benchmark.

## Environment update

Docker Engine 29.1.3, Compose 2.40.3 and Buildx 0.30.1 are now installed on Ubuntu. The daemon pulled and ran hello-world. The project database accepted a TCP connection, Redis answered PONG, and the MinIO readiness and Flower endpoints each returned HTTP 200. Measurements are in analysis/out/service_health.json.

The team selected English. The corpus now contains all sixteen Python 3.13.9 tutorial chapters. The corpus manifest and pinned pretrained encoder checks are in analysis/out/.

## Uploaded checkout recheck

On 2026-11-28 the uploaded history started at `2387bfc` on `main`. Work continued on `u3t01`. The current environment reports 12 CPUs and 15,127,872 KiB total RAM. Docker Compose parses the Compose file, but the execution sandbox gets permission denied on `/var/run/docker.sock`. Hugging Face resolution fails with `Temporary failure in name resolution`. The transferred own model is a 134-byte Git LFS pointer. See `analysis/out/local_checkpoint_check.json` for the observed failure and `analysis/out/own_model_check.json` for the prior workstation's successful check.

The current corpus contains 16 chapters, 36,941 words and 250,822 bytes. Every chapter's byte count and SHA-256 match `analysis/out/corpus_manifest.json`. The unit tests use the synthetic fixture and scripted encoder or agent responses. See `analysis/out/test_logs/` for current local verification.
