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
