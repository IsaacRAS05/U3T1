# U3T01 checkpoint — blind pool ready

- **Branch:** `u3t01`. Base commit: `70fac9b`. The verification evidence, updated report, and new scripts are local working-tree changes. This file records a pause point, not a Git commit.
- **Verified stack:** Docker Compose recovered from `No space left on device` using the existing image and named volumes. Migration exited 0. The mounted team checkpoint, three-encoder API and browser smoke checks, priority, SIGKILL recovery, Redis outage recovery, persistence, and fresh-clone smoke with cached model assets passed.
- **Evaluation corpus:** the active index was verified to contain exactly the 16 completed Python 3.13.9 chapters. Extracted SHA-256 hashes matched the manifest. There are 803 chunks and 2,409 vectors. See [active-index evidence](../analysis/out/test_logs/live_active_manifest.json) and [database measurements](../analysis/out/db_stats.md).
- **Acceptance audit:** [29 PASS, 10 PARTIAL, 0 FAIL, 2 HUMAN-PENDING](../SELF_AUDIT.md). Current findings and limitations are in [REPORT.md](../REPORT.md) and [D-015](DECISIONS.md#d-015--recover-startup-without-changing-service-probes-or-volumes).
- **Benchmark freeze:** The team confirmed `Q001`–`Q020` and `Q023`. `bench.pool` passed on the live index and generated `bench/judging_pool_5b8bbfeefab8.csv`; the [verification log](../analysis/out/test_logs/live_pool_check.json) confirms 514 blank ratings per judge and 1,050 ranked results across five configurations. Identical copies are at `bench/judge_a.csv` and `bench/judge_b.csv` locally.
- **Provisional runs:** [Automatic-rubric benchmark](../bench/results/PROVISIONAL_rubric/summary.md) and [scripted agent comparison](../bench/results/PROVISIONAL_agent/comparison.md) completed on real retrieval. See D-017 for limitations and the README for reproduction commands.

## Resume here

1. Give each judge only their copy of the blind sheet and the [protocol](../bench/protocol.md). Obtain both completed sheets, judge names and time spent. Run `bench.merge_judgments`, resolve differences, then run `bench.score` and `analysis.slices` for `own`, `sym`, `e5`, `e5_noprefix` and `e5_swapped`.
2. Have the team configure `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in the ignored local `.env`. With the retrieval configuration selected, run `bench.compare_agent` and review the stored answers, citations and traces. No live agent results exist at this checkpoint.
3. Incorporate the measured results into the report and audit. See the [README](../README.md) for commands. Preserve Docker volumes and keep credentials and model weights outside Git.
