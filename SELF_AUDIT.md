# U3T01 acceptance audit

Live and offline evidence is in [analysis/out/test_logs](analysis/out/test_logs/). This Docker-enabled run supersedes the earlier denied-socket and pointer-only checks. The judged benchmark and live-provider comparison remain gated by team inputs.

| Criterion | Verdict | Evidence or remaining verification |
| --- | --- | --- |
| AC-01 · Fixed chunking rationale | PASS | The report, `app/chunking.py` and the prior `chunk_profile.json` agree on token budget and overlap. |
| AC-02 · No chunking sweep | PASS | The branch configures one window. The chunk profiling script checks mechanical bounds on that configuration. |
| AC-03 · Token-safe chunks | PASS | `live_profile.txt`: all 803 tutorial chunks fit the 112-token budget under all three pinned tokenizers. Offline tests cover bounds and offsets. |
| AC-04 · pgvector in Compose | PASS | `live_startup.txt`: migration exited 0; `pg_extension` returned `vector` 0.8.1. |
| AC-05 · Chunk and vector schema | PASS | `live_startup.txt`: live schema shows chunk text, position, source FK and typed vector tables with cascades. |
| AC-06 · Lifecycle registry | PASS | `live_startup.txt` has live registry DDL; `live_lifecycle.json` has populated status, stage, activation, attempt count and timestamps. |
| AC-07 · Async ingestion | PASS | `live_lifecycle.json` and `live_smoke.txt`: HTTP 202, observed stages from queued/processing to indexed, and completed retrieval. |
| AC-08 · UI stage display | PASS | `grading_ui.txt` and `docs/screenshots/processing.png`: Chrome observed `EMBEDDING_OWN` and `COMPLETED · INDEXED` after upload. |
| AC-09 · Dimension enforcement | PASS | `live_dimensions.txt`: real migration rejected incompatible dimensions for `own`, `sym` and `e5` and rolled back. |
| AC-10 · Vector type justification | PASS | `REPORT.md` explains float32 and contrasts computed halfvec payloads; `db_stats.md` records measured sizes. |
| AC-11 · Upload and list | PASS | `live_lifecycle.json` and `live_ui.txt`: API returned 202 and the browser listed its completed upload. |
| AC-12 · Active-only for all models | PASS | `retrieval_smoke.json`: fixture disappeared from all three search paths on deactivation and returned on activation. |
| AC-13 · Reactivation reuses index | PASS | `live_lifecycle.json`: chunk/vector `xmin` and `ctid`, job attempts and start time unchanged on reactivation. |
| AC-14 · DB and raw object deletion | PASS | `live_lifecycle.json`: zero rows for the deleted fixture and MinIO returned `NoSuchKey`. |
| AC-15 · Search UI and scores | PASS | `grading_ui.txt` and `docs/screenshots/search.png`: Chrome verified three selector options and a real result with source, chunk and score. |
| AC-16 · Three working embedders | PASS | `live_lifecycle.json` records `/models`; `live_active_manifest.json` records one vector per chunk per model for every chapter. |
| AC-17 · E5 role decision | PASS | The report cites the model card. The offline prefix test verified correct and experimental roles. |
| AC-18 · Wrong E5 variants | PARTIAL | Both variants scored in `PROVISIONAL_rubric/summary.md`; the human-judged comparison remains pending. |
| AC-19 · At least 20 approved queries | PASS | Team approved `Q001`–`Q020` and `Q023`. `bench/queries.csv` and `live_pool_check.json` verify 21 distinct approved, answerable rows. |
| AC-20 · Independent relevance judgments | HUMAN-PENDING | Frozen pool ready: 514 rows per judge. Two team members must complete `judge_a.csv` and `judge_b.csv` independently and resolve disagreements. |
| AC-21 · Metric rationale and tests | PASS | Report states the formulas. Unit tests passed for graded metrics and a synthetic five-configuration scorer. |
| AC-22 · One common summary | PARTIAL | Provisional table scores all five configurations on actual rankings with rubric labels. Publish the human-judged table separately. |
| AC-23 · Winners and prefix cost | PARTIAL | Provisional slices and paired prefix costs use real rankings and automatic labels. No human-judged comparison yet. |
| AC-24 · Team encoder analysis | PARTIAL | `encoder_diagnostics.json` measures fragmentation and score distributions; the report proposes retraining based on observed provisional misses. Confirm with human judgments. |
| AC-25 · Vector counts and bytes | PASS | `db_stats.md`: 2,409 vectors and measured heap, index and auxiliary size per table. |
| AC-26 · Exact query plans | PASS | `explain.json` contains captured plans and latency across three filter cases for every encoder; `REPORT.md` interprets results. |
| AC-27 · Lifecycle costs | PARTIAL | `lifecycle_costs.json` measures SQL toggle and cascading delete. `lifecycle_api.json` adds HTTP upload/toggle/delete and failed-fixture retry. Successful re-embedding on retry, isolated object-store timing and the denormalized-flag experiment remain open. |
| AC-28 · Two diagnosed retrieval failures | PARTIAL | Report discusses two observed misses from provisional rankings; confirm with human judgments. |
| AC-29 · OpenAI-compatible tool loop | PARTIAL | Scripted provider exercised real search and stored traces under `PROVISIONAL_agent`; external provider remains untested. |
| AC-30 · Citation validation | PARTIAL | Unit tests cover forged citations and scripted comparison validated real chunk references. Live citation quality remains untested. |
| AC-31 · Report and agent settings | PARTIAL | `live_agent_settings.json` matches report defaults. Provider and benchmark-selected retrieval configuration are pending. |
| AC-32 · Five live comparisons | HUMAN-PENDING | Configure the provider in the local `.env` and review the comparison questions. Run after real ingestion. |
| AC-33 · Credential hygiene | PASS | `.env` is ignored and untracked. The tracked-file key-pattern scan returned no matches. |
| AC-34 · Pinned dependencies and images | PASS | Direct dependencies and image references have exact pins or digests. Docker built the image and the fresh clone reused cached build layers successfully. |
| AC-35 · Team names included | PASS | The report keeps the existing DATA 9B author line. The team should confirm spelling. |
| AC-36 · Priority start order | PASS | `stack_priority.json`: three high, three normal, then three low jobs; invalid priority returned HTTP 422. |
| AC-37 · Hard-kill recovery | PASS | `stack_recovery.json` and `live_recovery.txt`: SIGKILL recovery on attempt two without duplicate vectors; exhaustion on three attempts; Redis outage and recovery verified. |
| AC-38 · Volume persistence | PASS | `stack_persistence.json` and `live_persistence.txt`: PostgreSQL tuples and MinIO object survived `down`/`up`. |
| AC-39 · Full fresh-clone smoke | PASS | `grading_fresh_clone.txt`: rerun on a clean clone of the current committed branch, fresh data volumes and pre-provisioned checkpoint and model snapshots (D-015). |
| AC-40 · Numerical traceability | PARTIAL | Current corpus/index/DB measurements cross-checked below. Recheck once the judged results and live-agent analysis are added. |
| AC-41 · Verify the pinned team model | PASS | `test_logs/own_model_check.json` verifies pinned SHA-256, CPU inference, 768 dimensions, 128-token cap, explicit normalization and no hidden prompt. |

Verdicts across all 41 criteria: 29 PASS, 10 PARTIAL, 0 FAIL, 2 HUMAN-PENDING.

## Report number checks

| Values | Source |
| --- | --- |
| 16 chapters and 36,941 words | Local files checked against `corpus_manifest.json` |
| 803 chunks, 56 median words, 378 median characters and 112 maximum tokens | `test_logs/live_profile.txt` |
| 437,951,304 bytes, 768 dimensions, 128-token model limit, sanity cosines 0.832 and 0.470 | `test_logs/own_model_check.json` |
| 16 active completed documents; 803 vectors per encoder; 2,409 total; 13,582,336 and 5,324,800 relation bytes | `test_logs/live_active_manifest.json` and `db_stats.json` |
| 20 exact-query samples per cell, three filter cases, medians and p95s; SimSCE sort input 803 vs. 293 | `explain.json` |
| 0.048, 0.031 and 2.523 ms median SQL lifecycle costs | `lifecycle_costs.json` |
| 11 passing unit tests | `test_logs/container_unittest.txt` |
| 21 approved questions, four drafts, 1,050 ranked hits, 514 rows per judge | `bench/queries.csv` and `test_logs/live_pool_check.json` |
| Provisional nDCG@10 and label coverage; scripted counts for citations, second searches and abstention | `bench/results/PROVISIONAL_rubric/` and `test_logs/provisional_agent.txt` |
| Pieces per word, fraction of words split into three or more pieces, and mean top-1 to top-10 score gap | `encoder_diagnostics.json` |
