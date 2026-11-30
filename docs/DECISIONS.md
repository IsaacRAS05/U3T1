# U3T01 decisions

## D-001 · Local model verification

Use revision 28285c2e67967644d8482b8b0dc95b1da23dc8fa of Elpapudex/SimSCE_supervised_full. The nested checkout contains only the LFS pointer. Copy the JSON configuration into the ignored .cache/own-model directory, download the pinned weights there, and validate their SHA-256 against the pointer before inference. This preserves the supplied checkout. The .env file selects the cached copy for this workstation.

## D-002 · Corpus selection (NEEDS-HUMAN)

The workspace contains no designated document collection. Use tests/fixtures/library_hours.txt solely as a synthetic ingestion fixture. Supply the intended corpus before collecting relevance judgments and measuring retrieval quality.

## D-003 · Initial concurrency

Start performance testing with one worker process. The host reports 6.2 GiB of RAM and eight CPUs available to the shell. Three simultaneously loaded encoders will require a measured memory check before increasing concurrency.

## D-004 · Public English corpus (resolves D-002)

The team authorized a public English collection. Use the Python Software Foundation's 3.13.9 tutorial in its published plain-text format. A release-specific archive and checksum allow the same documents to be reconstructed after a fresh clone. Keep the license outside the ingestion directory. English benchmark questions should represent programmers looking up practical problems.

## D-005 · CPU retrieval configuration

Use English all-MiniLM-L6-v2 as the symmetric baseline and multilingual-e5-base as the asymmetric model. Preserve the public Hub revision of each in analysis/out/pretrained_revisions.json. The E5 model card specifies query and passage roles. Apply prefixes and normalization centrally and measure no-prefix and reversed-prefix variants separately.

## D-006 · Single chunking configuration

For each document take word-aligned windows fitting 112 tokens under all three passage tokenizers, with eight trailing words of overlap when possible. This leaves room in the 128-token training window of the team encoder. Preserve character offsets and stable identifiers derived from the content hash and offsets. Validate the mechanical bounds across the collection without tuning retrieval quality.

## D-007 · Local service installation

Install the Ubuntu Docker Engine, Compose v2 and Buildx packages. Publish the local project's ports on loopback. Persist PostgreSQL, Redis and MinIO data in named volumes. Both upstream MinIO registry attempts failed; use the Bitnami packaged MinIO binary pinned by image digest. Its data mount is /bitnami/minio/data.

## D-008 · Recovery and visibility

Use three named Celery queues ordered high, normal, low and one worker process. Every task atomically claims a queued document and renews a UUID lease during processing. The periodic reaper republishes stale queued jobs and expired worker leases, with a three-attempt ceiling. Only the lease owner can finalize an attempt. The index and completed status are committed together, so searches see complete documents. Stage updates report parsing, chunking and the current encoder.

## D-009 · Exact search and lifecycle

Store vectors in three dimension-constrained tables. Search joins the document registry to exclude inactive or unfinished jobs and orders by cosine distance with deterministic tie breakers. Deactivation and reactivation update a registry flag. Deletion removes the MinIO object and cascades the registry deletion to chunks and embeddings.

## D-010 · Reproduce the uploaded checkout

The upstream archive was imported on `main`. Continue on `u3t01` using the checkout's instructions and handoff. Ignore local environment files, downloaded models, corpus files and bytecode. Remove the previously tracked copies of those generated assets from the branch while preserving the working files and original history. Obtain models and corpus by pinned revision or archive checksum.

## D-011 · Gate startup on the schema migration

Run `app.db_init` once per Compose startup before the API, worker and reaper. Take a transaction advisory lock, apply the additive schema and fail if a stored vector type has the wrong dimension. Keep the existing MinIO data mount and project volume names. Create the bucket after MinIO reports ready. Add a named Hugging Face cache and mount any verified own checkpoint read-only. Default to one worker with non-preemptive high → normal → low scheduling. An ongoing high load can starve low-priority jobs. Keep the legacy queue available for pending messages from the original stack.

## D-012 · Recover publication and preserve document lifecycle

Keep PostgreSQL as the status source and disable unused Celery result writes. Return HTTP 202 for a durable upload during a broker outage and let the reaper retry publication. A manual retry resets a failed job and increments its generation. A worker checks its lease before any final writes. For deletion, commit the cascading DB delete before removing the raw object from MinIO. If storage cleanup fails, log the object and return HTTP 502 so the cleanup failure is visible.

## D-013 · Freeze benchmark inputs before labeling

Use a repeatable-read database snapshot with the exact manifest-verified active documents and the approved answerable questions. Store chunks, rankings, input hashes and dependency versions. Keep optional E5 variants in memory, cache vectors by model revision/configuration/chunk digest, and compare correct E5 scores and ordering to the shared exact SQL path. Record human agreement and reject changed judge sheets or judgments from a different pool.

## D-014 · NEEDS-HUMAN and local verification gates

The earlier execution could not access the Docker daemon or Hugging Face, and saw a 134-byte LFS pointer. D-015 supersedes those environment blockers. The team's previous artifacts remain historical evidence. D-016 records the query approval; independent judging and resolution, live provider configuration, and review of the final report and author names remain pending.

## D-015 · Recover startup without changing service probes or volumes

- **Observation:** Redis logged `Can't open or create append-only dir appendonlydir: No space left on device`; MinIO setup logged `echo: write error: No space left on device`; PostgreSQL `initdb` could not create `pg_wal` for the same reason. All three had recovered by inspection. Redis and MinIO had empty `.State.Error` and successful latest `.State.Health.Log` entries. The first Compose invocation had left `migrate` and the application containers in `Created`.
- **Decision:** Resume with `docker compose up --no-build -d --wait --wait-timeout 180` after confirming available filesystem space and inodes. The storage error did not warrant changing the health checks or disabling persistence. Compose reused the application image and kept the named volumes. The migration exited 0 and the API became healthy.
- **Test isolation:** `u3t01-test-evidence` and the fresh clone used separate PostgreSQL, MinIO and Redis volumes. With limited disk space, a temporary Compose override set `volumes.hf_cache.external: true`, `volumes.hf_cache.name: u3t1_hf_cache` and `HF_HUB_OFFLINE: "1"` on `api` and `worker`. This shared only pre-provisioned model snapshots; the own checkpoint was mounted read-only. No volumes were deleted.
- **Evidence:** `analysis/out/test_logs/live_startup.txt`, `live_pretrained.txt`, `fresh_clone_live.txt` and `stack_*.json`.

## D-016 · Freeze the team-approved question set

The team approved `Q001`–`Q020` and `Q023` after the answerability review. The other four remain drafts. The live pool validated the active corpus and E5 SQL/in-memory consistency and produced `judging_pool_5b8bbfeefab8.csv` with 514 rows. Keep `bench/results/run.json` and its fingerprints with the run. Distribute only the protocol and identical blind sheets to judges, not the rankings or the answerability review. The provider fields were still unset when the pool was generated.

## D-017 · Provisional benchmark and scripted provider

The team requested a simulation instead of filling the sheets. `bench.provisional` applies a disclosed, chapter-scoped rubric to the frozen blind pool before scoring, and exercises the shared metric and slice code with isolated files. The labels are automatic and have no inter-judge agreement statistic. `bench.simulate_agent` injects a scripted provider into the production loop with real database retrieval. Its excerpts and abstention control do not measure LLM behavior. Keep the outputs under `bench/results/PROVISIONAL_*`; the assignment's human and live-provider criteria remain open.

## D-018 · Score human labels and select live retrieval

The team returned two independently graded sheets and requested anonymous reviewer IDs. The merge and scorer ran on the frozen pool. Use `sym` for the final NVIDIA comparison because MiniLM led the judged benchmark. Keep the earlier `own` comparison as a baseline. Report fallback answers and citation limitations as observed; a returned chunk identifier is not sufficient evidence of answer quality.
