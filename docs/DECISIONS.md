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

The present execution cannot access the Docker daemon. Hugging Face DNS resolution fails and the supplied LFS file is a 134-byte pointer. The team's previous model and service artifacts are retained as historical evidence. Local checks for this checkout are recorded separately. Live measurements depend on a Docker-enabled run with the full checkpoint and a reachable model cache or Hub. Team members must approve at least twenty answerable questions, judge the same blind pool independently, resolve differences, configure the live LLM in `.env`, and review the final report and author names.
