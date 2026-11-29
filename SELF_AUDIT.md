# U3T01 acceptance audit

This audit records the continuation of the uploaded repository. Current offline logs are in [analysis/out/test_logs](analysis/out/test_logs/). Model and service reports transferred from the previous workstation are historical evidence. The current checkpoint verifier found a Git LFS pointer, and the fresh-clone smoke test reached a denied Docker socket.

| Criterion | Verdict | Evidence or remaining verification |
| --- | --- | --- |
| AC-01 · Fixed chunking rationale | PASS | The report, `app/chunking.py` and the prior `chunk_profile.json` agree on token budget and overlap. |
| AC-02 · No chunking sweep | PASS | The branch configures one window. The chunk profiling script checks mechanical bounds on that configuration. |
| AC-03 · Token-safe chunks | PARTIAL | Offset and budget checks pass with a stub tokenizer. Rerun `scripts.profile_chunks` with the three pinned tokenizers. |
| AC-04 · pgvector in Compose | PARTIAL | Fresh-clone Compose configuration passed. Query `pg_extension` on the migrated database. |
| AC-05 · Chunk and vector schema | PARTIAL | Migration defines text, source, position and typed vectors. Inspect the live schema. |
| AC-06 · Lifecycle registry | PARTIAL | Models and API carry state. Capture state from a live upload. |
| AC-07 · Async ingestion | PARTIAL | Pipeline and smoke test are present. Run an upload and retain worker stages and results. |
| AC-08 · UI stage display | PARTIAL | Dashboard renders status and stage. Capture a running-stack walkthrough. |
| AC-09 · Dimension enforcement | PARTIAL | Migration checks the dimension for all three tables. Exercise startup and a dimension mismatch against PostgreSQL. |
| AC-10 · Vector type justification | PARTIAL | Report contains computed bytes. Run `analysis.measure_db` for measured bytes. |
| AC-11 · Upload and list | PARTIAL | Routes and dashboard are implemented. Verify in the running stack. |
| AC-12 · Active-only for all models | PARTIAL | SQL filter test passed. Run the API smoke check across all models. |
| AC-13 · Reactivation reuses index | PARTIAL | Smoke check compares chunks, vector counts and attempts. Capture DB tuple identities and task counts in a live run. |
| AC-14 · DB and raw object deletion | PARTIAL | Cascading deletion and MinIO cleanup are implemented. Verify raw-object absence and row counts in the live stack. |
| AC-15 · Search UI and scores | PARTIAL | Search display and selector are implemented. Run and capture the dashboard with real retrieval results. |
| AC-16 · Three working embedders | PARTIAL | Historical checks exist for the three models. Run corpus ingestion and compare vector counts. |
| AC-17 · E5 role decision | PASS | The report cites the model card. The offline prefix test verified correct and experimental roles. |
| AC-18 · Wrong E5 variants | PARTIAL | Both variants are implemented. Run the frozen, judged comparison and publish their rows. |
| AC-19 · At least 20 approved queries | HUMAN-PENDING | Team approval required in `bench/queries.csv`. All 25 rows are draft. |
| AC-20 · Independent relevance judgments | HUMAN-PENDING | Two team members must grade the frozen pool and resolve disagreements after real indexing. |
| AC-21 · Metric rationale and tests | PASS | Report states the formulas. Unit tests passed for graded metrics and a synthetic five-configuration scorer. |
| AC-22 · One common summary | PARTIAL | Scorer produced five rows in a temporary synthetic test. Publish the real table after the human judgments. |
| AC-23 · Winners and prefix cost | PARTIAL | Slice and paired-cost generators are present. Run and interpret them with real rankings. |
| AC-24 · Team encoder analysis | PARTIAL | Provenance and hypotheses are declared. Run diagnostics on observed errors and then refine the retraining proposal. |
| AC-25 · Vector counts and bytes | PARTIAL | Storage measurement script is present. Generate DB evidence on the real index. |
| AC-26 · Exact query plans | PARTIAL | Plan collector covers all three encoders and three filter cases. Run and interpret captured plans. |
| AC-27 · Lifecycle costs | PARTIAL | SQL toggle and delete measurements are scripted. End-to-end upload and retry timing, object-store timing and the denormalized flag experiment remain open. |
| AC-28 · Two diagnosed retrieval failures | PARTIAL | Candidate extraction is implemented. Diagnose at least two cases from judged live rankings. |
| AC-29 · OpenAI-compatible tool loop | PARTIAL | Fake-client suite passed. Run against a configured provider and preserve traces. |
| AC-30 · Citation validation | PARTIAL | Tests covered valid and forged citations. Verify source opening and citation quality against live answers. |
| AC-31 · Report and agent settings | PARTIAL | Report and prompt describe the defaults. Confirm the live provider model and retrieval winner and capture settings. |
| AC-32 · Five live comparisons | HUMAN-PENDING | Configure the provider in the local `.env` and review the comparison questions. Run after real ingestion. |
| AC-33 · Credential hygiene | PASS | `.env` is ignored and untracked. The tracked-file key-pattern scan returned no matches. |
| AC-34 · Pinned dependencies and images | PARTIAL | Direct dependencies and all image references have exact pins or digests. Resolve and build the image on a Docker-enabled host. |
| AC-35 · Team names included | PASS | The report keeps the existing DATA 9B author line. The team should confirm spelling. |
| AC-36 · Priority start order | PARTIAL | The isolation test is available as `scripts.check_stack priority`. The daemon is inaccessible here. |
| AC-37 · Hard-kill recovery | PARTIAL | The isolation test is available as `scripts.check_stack recovery`. The daemon is inaccessible here. |
| AC-38 · Volume persistence | PARTIAL | The isolation test is available as `scripts.check_stack persistence`. The daemon is inaccessible here. |
| AC-39 · Full fresh-clone smoke | FAIL | Fresh clone and Compose configuration passed. The end-to-end command failed at `/var/run/docker.sock`. See `fresh_clone_full.txt`. |
| AC-40 · Numerical traceability | PARTIAL | Corpus and prior-profile values cross-checked below. Live measurements and their report traces remain pending. |
| AC-41 · Verify the pinned team model | FAIL | Current verifier found a 134-byte LFS pointer. Prior workstation results do not verify a model on this checkout. |

Verdicts across all 41 criteria: 6 PASS, 30 PARTIAL, 2 FAIL, 3 HUMAN-PENDING.

## Report number checks

| Values | Source |
| --- | --- |
| 16 chapters and 36,941 words | Local files checked against `corpus_manifest.json` |
| 803 chunks, 56 words, 378 characters and 112 maximum tokens | Transferred `chunk_profile.json` |
| 128-token team model limit and the two sanity cosines | Transferred `own_model_check.json` and the encoder configuration |
| Vector dimensions 384 and 768 and derived storage 1,544 and 3,080 bytes | Registry and pgvector format formula |
| 134-byte local checkpoint file | `local_checkpoint_check.json` |
| 11 offline tests | `offline_unittest.txt` |
| 25 draft questions | `bench/queries.csv` |
