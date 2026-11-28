# U3T01 Project Handoff

**Purpose:** Resume this project on another computer without relying on the original workstation's chat history.  
**Prepared:** 2026-11-28  
**Repository:** `Yubartaaa/document_intelligence`  
**Branch:** `u3t01`  
**Last committed revision observed:** `4085017` — `feat: verify the U3T01 checkpoint and prepare local setup`

> This handoff records both the assignment context and the verified state of the working tree. It is not a claim that the project is complete. Keep the original `U3T01_WORKER_INSTRUCTIONS.md` as the detailed specification whenever it is available; its current source copy is outside the repository at `/home/isaac/Downloads/U3T01_WORKER_INSTRUCTIONS.md`.

## 1. First: preserve and transfer the actual work

The current branch has substantial **uncommitted and untracked work**. A normal clone of the last commit will not contain it. Before switching computers:

1. Transfer the complete working tree (including hidden files needed for Git), or transfer the committed repository plus all modified and untracked files shown by `git status`. Do not assume a clone alone is enough.
2. Keep `.env`, model weights, Hugging Face caches, and any credentials out of Git and out of public/shared archives. Transfer secrets only through a private, secure method; creating a fresh `.env` from `.env.example` is also fine.
3. The checkpoint checkout `SimSCE_supervised_full/` is only about 1.2 MB and its `model.safetensors` was previously found to be a Git-LFS pointer. A verified full checkpoint was present under `.cache/own-model/` on the old workstation (the `.cache` directory was about 2.1 GB). Transfer the full weights privately or download the pinned model revision on the new machine.
4. The corpus is present locally under `corpus/python-tutorial/` but is not in the current Git status; regenerate it with `python3 scripts/prepare_corpus.py` if needed. The corpus preparation script records release/checksum information.
5. On the new machine, confirm the active `.env` `OWN_MODEL_DIR` points to a directory containing the **full** model and that this host path is what Compose mounts at `/models/own`. Do not rely on the current Compose default blindly: it points at `./SimSCE_supervised_full`, which may contain only the LFS pointer.
6. Preserve the current branch and uncommitted work; do not reset, clean, or overwrite it while transferring.

The working tree at handoff included modified tracked files (`.env.example`, `README.md`, `app/main.py`, `app/models.py`, `app/routers/documents.py`, `app/schemas.py`, `app/static/index.html`, `app/worker.py`, `docker-compose.yaml`, `dockerfile`, `docs/DECISIONS.md`, `docs/RECON.md`, `requirements.txt`) and untracked implementation/output files under `REPORT.md`, `analysis/`, `app/`, `bench/`, `scripts/`, and `tests/`. Use `git status --short --branch` on the source machine for the authoritative inventory.

## 2. Assignment goal and non-negotiable rules

The project is U3T01, “From Documents to Vector Search.” Extend the existing FastAPI + Celery + Redis + MinIO + PostgreSQL document pipeline into a persistent, asynchronous, searchable system with:

- PostgreSQL + pgvector, persistent storage, priority-aware queues, and recovery of jobs after worker loss.
- Three embedding models; deterministic, token-safe chunking; active-only exact cosine search.
- A UI for upload, processing status, activation/deactivation, deletion, search, and an agent.
- At least 20 approved queries, human relevance judgments, a common benchmark for all model configurations, analysis artifacts, and an evidence-based report/self-audit.
- An OpenAI-compatible tool-calling agent that searches the corpus and validates document/chunk citations.
- A final strict review against all 41 acceptance criteria in the original instructions.

Rules to preserve:

- Never invent measurements, judgments, model facts, citations, test output, screenshots, or agent results. Trace report numbers to generated files.
- Keep the existing architecture; do not replace its core services.
- Keep dependencies and container images pinned.
- Log design decisions in `docs/DECISIONS.md`.
- Do not sweep retrieval quality across chunking settings; one fixed, justified configuration only.
- Keep one retrieval implementation (`app/search.py::search`) for product search, benchmark, and agent.
- Keep model prefix logic in the encoder only.
- Do not proceed past a failed phase verification without resolving or documenting the blocker.
- Keep credentials, `.env`, corpus, model weights, and caches out of source control. Avoid printing expanded Compose configuration because it may expose secrets.
- Do not use `docker compose down -v` on valuable data; it deletes volumes.
- **Do not run model training or fine-tuning on the local computer.** If any training is needed or chosen, run it on a suitably provisioned cloud machine so the local computer is not overloaded or damaged. The assignment requires analysis and retraining recommendations, not actually retraining a model; do not start a training job unless it is explicitly needed.

## 3. Project facts and current setup

### Corpus

- The team selected the public English Python 3.13.9 tutorial, with 16 chapter text files under `corpus/python-tutorial/`; the navigation index is excluded because it duplicates headings.
- The report describes 36,941 whitespace-separated words including code. `analysis/out/chunk_profile.json` records 803 chunks, median 378 characters / 56 words, and a maximum of 112 tokens under each configured tokenizer.
- Reconstruct the corpus with `python3 scripts/prepare_corpus.py`. Check `analysis/out/corpus_manifest.json` for the recorded source and hashes.
- The fixture `tests/fixtures/library_hours.txt` is synthetic and is not the evaluation corpus.

### Embedding models

- **Own model:** `Elpapudex/SimSCE_supervised_full`, pinned revision `28285c2e67967644d8482b8b0dc95b1da23dc8fa`; 768 dimensions, max sequence length 128, English uncased BERT, trained on SNLI per the supplied metadata. No query/document prefixes; explicitly normalize vectors.
- **Symmetric baseline:** `sentence-transformers/all-MiniLM-L6-v2`, pinned revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, 384 dimensions.
- **Asymmetric baseline:** `intfloat/multilingual-e5-base`, pinned revision `d128750597153bb5987e10b1c3493a34e5a4502a`, 768 dimensions. The intended settings are `query: ` for user queries and `passage: ` for stored chunks. Also benchmark no-prefix and swapped-prefix variants.
- `analysis/out/own_model_check.json` records a successful prior offline own-model check. `analysis/out/pretrained_check.json` records prior checks for the two pretrained models. These do not prove that the Docker stack or the end-to-end search benchmark currently works.
- Model/library compatibility target from the original spec: Sentence Transformers 5.7.0, Transformers 5.17.0, CPU PyTorch 2.11.0. The Dockerfile installs CPU torch separately, then the pinned requirements.
- **Training/fine-tuning policy:** no local training, even for small experiments. If future work actually trains or fine-tunes an encoder, use a cloud GPU/compute instance, keep checkpoints and logs in managed cloud storage, and retrieve only needed artifacts afterward. For this assignment, report evidence-based retraining proposals; training itself is not a deliverable.

### Chunking

- The current chosen configuration is word-aligned windows up to 112 tokens (under all three passage tokenizers), with up to eight words of trailing overlap. Preserve character offsets and stable chunk IDs.
- This is one declared configuration, not a retrieval-quality sweep. Confirm that the implementation and report remain consistent with one another and that tests check actual model tokenizers rather than only character-count proxies.

### Current implementation map

- `app/worker.py`, `app/queue.py`, and `app/reaper.py`: Celery task handling, priority queue dispatch, and periodic reconciliation/requeue logic.
- `app/chunking.py`, `app/embedding/encoder.py`, and `app/indexing.py`: chunk construction, model loading/prefix/normalization, and vector indexing.
- `app/search.py`, `app/routers/retrieval.py`, and `app/agent.py`: exact retrieval, retrieval/lifecycle endpoints, and agent tool loop.
- `app/static/index.html`: browser dashboard.
- `bench/pool.py`, `bench/merge_judgments.py`, `bench/score.py`, and `bench/compare_agent.py`: pool generation, judgment merging, scoring, and direct-vs-agent tooling.
- `analysis/measure_db.py`, `analysis/lifecycle_costs.py`, `analysis/slices.py`, `scripts/profile_chunks.py`, and related files: analysis tooling in progress.
- `tests/test_u3t01.py`: current offline regression tests.

### Existing docs and outputs

- `docs/DECISIONS.md`: decisions D-001 through D-009, including the checkpoint, corpus, chunking, service installation, recovery, and lifecycle approach.
- `docs/RECON.md`: starting environment and prior model/service checks. Some entries describe earlier states; re-check any claims against the present machine.
- `REPORT.md`: report draft with the corpus, model, chunking, and setup context. It explicitly says retrieval scores, storage measurements, lifecycle tests, and live agent comparison are pending. It lists team members; confirm the names/spelling with the team before submission.
- `bench/queries.csv`: 25 candidate English queries, all currently `DRAFT`.
- `bench/protocol.md`: proposed two-judge, pooled, graded relevance protocol; human names, counts, agreement, and resolved judgments are not yet present.
- There is no `bench/qrels.csv`, no `SELF_AUDIT.md`, and no final `bench/results/summary.md` or final benchmark evidence at handoff.

## 4. Environment status at handoff

- The previous workstation had Docker Engine/Compose installed and previously recorded successful health checks in `analysis/out/service_health.json`.
- **At the time this handoff was prepared, this execution could not access the Docker daemon:** `docker compose ps` and `docker info` returned permission denied for `/var/run/docker.sock`. That means current container startup, persistence, end-to-end ingestion, and integration behavior were not verified in this session. On the next computer, ensure the Docker service is running and the user has authorized access to its socket; then run the checks below.
- Host Python observed: 3.14.4. The application container targets Python 3.11.
- `.venv` is local and should not be treated as portable. Recreate it or use the pinned container environment.
- An offline test run **did pass** on the source machine:

  ```sh
  OMP_NUM_THREADS=2 .venv/bin/python -m unittest tests.test_u3t01 -v
  ```

  Result: 3 tests passed (`test_graded_metrics`, `test_offsets_progress_and_bounds`, `test_role_prefixes`). This is only a small unit-level check; it is not the full required test plan.

## 5. Important implementation/specification gaps to resolve

Compare implementation to the original instructions before calling anything complete:

1. Current `docker-compose.yaml` has named `pgdata`, `redis_data`, and `minio_data` volumes and uses pgvector, but it does not define the spec's one-shot migration service or a named Hugging Face cache volume. MinIO has no Compose health check. Validate the DB extension/schema setup and service startup ordering on a working Docker host.
2. Compose currently has application bind mounts and sets service environment values in YAML. Check the actual `.env` / `.env.example` design and make sure no real credentials are committed or copied into the report.
3. The report says the dashboard supports lifecycle/search/agent, but this needs a real UI/API walkthrough. The current retrieval router implements model listing, search, activation/deactivation, deletion, stats, and agent endpoints; check document listing/status, chunk inspection, retry, and UI functionality against the assignment.
4. The queue/reaper implementation uses generation/lease fields and priority dispatch, but the original scripts required specific evidence: high/normal/low start order, hard-kill recovery without duplicates, exhausted attempts, and recovery from broker outage. These have not been verified by the three offline tests.
5. Current `bench/queries.csv` has 25 `DRAFT` rows. Human approval is required; do not score unapproved queries.
6. The judge pool must be generated from the final ingested corpus and fixed chunking configuration. Two judges need to label the same blind pool; disagreements need explicit resolutions. Any query/corpus/chunking changes invalidate the pool and judgments.
7. The benchmark must compare `own`, `sym`, `e5`, `e5_noprefix`, and `e5_swapped` over the same approved query set and stable chunk set. Generate results from the current real system; do not treat code presence or prior model sanity checks as benchmark results.
8. The live agent comparison requires a human-provided OpenAI-compatible endpoint/model/key. Use fake-client tests without a key; do not invent live answers.
9. `README.md` has stale project-structure paths and older benchmark command examples. Update it after confirming the final CLI commands and endpoints.
10. The full original instructions contain additional detailed acceptance evidence and pitfalls. Consult them when possible, particularly the build plan, Sections 5–9, and the final handoff requirements.

## 6. Ordered next steps

Start with the first incomplete/failed item and keep `docs/DECISIONS.md` current.

### A. Restore and verify the working environment

1. Transfer the complete working tree and the full model weights/corpus as described in Section 1.
2. Check `git status --short --branch`; preserve all work.
3. Set up Docker/Compose and verify daemon access. Do not expose `.env` values in logs or copied command output.
4. Recreate the local `.env` from `.env.example`, set `OWN_MODEL_DIR` to the complete local checkpoint folder, and set LLM fields only if doing a live agent run.
5. Run the pinned checkpoint verifier and pretrained model check. Confirm the full own-model weights are not an LFS pointer:

   ```sh
   python3 scripts/verify_own_model.py .cache/own-model
   python3 scripts/prepare_pretrained.py
   ```

   Adjust the first path only if the full model is stored elsewhere. Keep generated verification artifacts.

### B. Close the infrastructure and pipeline gaps

1. Review `docker-compose.yaml`, `dockerfile`, requirements, DB initialization/schema, and `.env.example` against the specification. Verify every pinned image tag/digest and dependency install on the target machine.
2. Verify named-volume persistence across `docker compose down` / `up` (never `down -v` against valuable data).
3. Verify pgvector extension and schema/dimension checks, health checks, and startup dependencies.
4. Run priority tests (including invalid priority -> 422 and observed scheduling order).
5. Run worker-kill, retry-ceiling, and broker-outage recovery tests. Confirm a recovered ingestion has no duplicate chunks/embeddings.
6. Verify all worker stages and API status reporting for each corpus document.

### C. Complete product functionality and tests

1. Review API/UI against upload, all-document listing, stages, chunks/text view, activate/deactivate, delete, retry, search model selector/results/scores, stats, and agent tab.
2. Confirm active-only filtering happens in SQL and deactivation/activation does not re-embed; deletion removes DB rows and MinIO object.
3. Check all document-derived UI values are rendered safely as text.
4. Add/run focused unit and integration tests for chunk token bounds, encoder prefix and normalization behavior, search table whitelist, lifecycle, pipeline, agent loop, and citations.
5. Run the complete relevant test suites and retain raw logs in the required location.

### D. Finish benchmark and analysis (requires human participation)

1. Verify the corpus manifest and final chunk count/configuration. Export a stable chunk set.
2. Review and approve at least 20 realistic queries in `bench/queries.csv` (`status=APPROVED`); the current 25 candidates are drafts only.
3. Build the blinded pooled judging set; have two named human judges independently grade the same passages. Record pool row counts, agreement, disagreements, and resolutions. Produce `bench/qrels.csv`.
4. Run every required model/configuration over the same queries/chunks. Save per-query results, the one summary table, confidence intervals, query slices, and paired per-query E5 wrong-prefix costs.
5. Generate corpus/tokenization diagnostics, DB/vector/table size evidence, exact-search EXPLAIN plans (normal and active-only), lifecycle measurements, and at least two evidence-backed retrieval failure cases.
6. Run fake-client agent loop tests. Once the human configures the live endpoint securely, run at least five direct-vs-agent comparisons and record citations, traces, latency, and errors.
7. Update `REPORT.md` only from generated artifacts; explicitly label pending or unrun work. Include the four U1T02 feedback fixes and evidence.
8. If new encoder training/fine-tuning becomes necessary, pause local compute work and run it only on a suitably sized cloud instance. Do not train on the handoff computer.

### E. Final packaging and examiner review

1. Update `README.md` with verified setup, ports, model/corpus provisioning, API, benchmark, analysis, agent, and test commands.
2. Produce `SELF_AUDIT.md` with a verdict and evidence for **each AC-01 through AC-41**. Allowed final verdicts: `PASS`, `PARTIAL`, `FAIL`, `HUMAN-PENDING`. Do not mark `PASS` based only on code inspection.
3. For each `FAIL`/`PARTIAL`, fix and rerun the specific check. `HUMAN-PENDING` is only appropriate for actual human-only inputs.
4. Verify a fresh-clone smoke test, Compose config, report-number traceability, all required benchmark rows, model/prefix/chunking consistency, feedback-fix evidence, team names, and secret hygiene.
5. Complete the human/team read-through. Record any deviations from the instructions with decision-log IDs.

## 7. Final acceptance review checklist

Use the authoritative descriptions and evidence requirements from the original spec. Current statuses below are **handoff observations**, not final audit verdicts.

| ID | Required final check | Handoff state |
|---|---|---|
| AC-01 | Chunking declared/defended and matches code/profile | Draft exists; final evidence/review needed |
| AC-02 | No chunking-parameter retrieval sweep | Must review implementation/history |
| AC-03 | No chunk exceeds all three model token limits | Profile says max 112; tokenizer-backed property test needed |
| AC-04 | pgvector in Compose and extension enabled | Image configured; live DB verification needed |
| AC-05 | Schema stores chunk text/source/position and embeddings | Code/schema and live schema verification needed |
| AC-06 | Registry lifecycle state is present and populated | Verify DB/API behavior |
| AC-07 | Async ingestion and stages work end-to-end | Not verified in this session |
| AC-08 | UI displays each document's stage/road | Walkthrough/screenshots needed |
| AC-09 | Per-model dimensions enforced | Encoder metadata exists; DB migration/dimension test needed |
| AC-10 | Vector type/storage justification has measured evidence | Draft arithmetic only; DB measurements pending |
| AC-11 | Upload and document list work | Integration verification needed |
| AC-12 | Deactivated documents absent from all model searches | Integration verification needed |
| AC-13 | Reactivation does not reprocess/re-embed | Zero-write/task evidence pending |
| AC-14 | Delete cascades vectors/chunks and removes raw object | Integration verification needed |
| AC-15 | Search UI includes results/source/scores/model selector | UI walkthrough needed |
| AC-16 | All three models used through ingestion | Prior encoder checks exist; indexed counts/API proof pending |
| AC-17 | E5 prefix rationale and behavior match model card/code | Draft and encoder code exist; source/test cross-check needed |
| AC-18 | At least one incorrect E5 config benchmarked | Benchmark results pending |
| AC-19 | At least 20 approved realistic queries | 25 candidates, all DRAFT |
| AC-20 | Human relevance judgments/protocol/agreement/resolution | Protocol draft; human judgments pending |
| AC-21 | Metric justified and implementation tested | Scorer and small test exist; full validation/report needed |
| AC-22 | One benchmark table includes every required config on same queries | Pending human judgments and run |
| AC-23 | Overall/slice winners and per-query wrong-E5 costs | Pending benchmark |
| AC-24 | Own-vs-pretrained diagnostics and retraining discussion | Model facts exist; corpus diagnostics/results pending |
| AC-25 | Vector counts and measured table sizes | Pending live DB |
| AC-26 | Normal/active-only EXPLAIN and interpretation | Pending live DB |
| AC-27 | Measured costs for lifecycle operations | Script exists; measurements pending |
| AC-28 | Two real diagnosed retrieval failure cases | Pending benchmark/human diagnosis |
| AC-29 | OpenAI-compatible tool loop tested and live trace | Implementation exists; tests/live run pending |
| AC-30 | Citations validated and backed by retrieved chunks | Implementation exists; test/live evidence pending |
| AC-31 | Actual agent settings and prompt declared | Draft exists; verify actual settings/report |
| AC-32 | At least five direct-vs-agent comparisons | Pending live key/run and analysis |
| AC-33 | No credentials in repo/report | Re-scan and inspect safely before submission |
| AC-34 | Dependencies and images pinned | Files appear pinned; verify Compose images and clean build |
| AC-35 | Complete team names in report | Names currently listed; team confirmation needed |
| AC-36 | Priority behavior verified | Implementation exists; system test pending |
| AC-37 | Killed-worker recovery exactly once | Reaper exists; kill/retry system test pending |
| AC-38 | Postgres/MinIO persistence across `down` | Volumes configured; system test pending |
| AC-39 | Fresh-clone smoke test succeeds | Script/evidence not yet present |
| AC-40 | Report figures trace to evidence; honesty cross-check | Final report/evidence review pending |
| AC-41 | Own checkpoint verified, pinned, 768-d, 128 tokens, normalized/no prefix | Prior offline check JSON exists; reproduce on destination machine |

## 8. Required human inputs still to confirm

- Confirm the full model weights are available on the destination machine and pass `scripts/verify_own_model.py`.
- Confirm the tutorial corpus is the approved evaluation corpus; regenerate if missing.
- Approve/edit at least 20 draft queries.
- Two judges: names, completed blinded sheets, resolved differences, agreement data.
- Live agent: choose/provide OpenAI-compatible base URL, model, and API key in local `.env` only.
- Confirm report team names/spelling. Current draft lists: Isaac Andrade, Elisabet Sulu, Rama Marin, Edgardo May, Ivan Martin.
- Final team read-through/sign-off of the report.

## 9. Safe starting commands on the next machine

From the repository root, after restoring files/assets and configuring a local `.env`:

```sh
git status --short --branch
python3 scripts/prepare_corpus.py                 # only if corpus files are missing
python3 scripts/verify_own_model.py <full-model-dir>
docker info                                       # confirms Docker daemon access
docker compose ps
docker compose config -q                         # validates without printing expanded config/secrets
docker compose up --build -d
docker compose ps
OMP_NUM_THREADS=2 .venv/bin/python -m unittest tests.test_u3t01 -v
```

Use `docker compose down` for a normal stop; it preserves named volumes. Do not use `docker compose down -v` unless intentionally running a disposable destructive test.

After startup, proceed with the targeted pipeline/system tests and approved benchmark workflow in Section 6. Check actual command interfaces in each script before running; the `README.md` benchmark command examples may be stale.

## 10. Completion definition

The work is complete only when all 41 acceptance criteria have evidence-backed `PASS` verdicts, or a precisely documented human-only `HUMAN-PENDING` remains; the fresh-clone smoke test succeeds; the report is grounded in saved outputs; human inputs are listed honestly; and secrets are absent. The final handoff should state verdict counts, remaining human steps, verified reproduction commands, and any decision-log deviations.
