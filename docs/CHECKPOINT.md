# U3T01 checkpoint — judged benchmark and live agent run

- **Branch:** `u3t01`. The judged benchmark, live agent runs and report update are recorded in the working tree.
- **Verified stack:** Docker Compose recovered from `No space left on device` using the existing image and named volumes. Migration exited 0. The mounted team checkpoint, three-encoder API and browser smoke checks, priority, SIGKILL recovery, Redis outage recovery, persistence, and fresh-clone smoke with cached model assets passed.
- **Evaluation corpus:** the active index was verified to contain exactly the 16 completed Python 3.13.9 chapters. Extracted SHA-256 hashes matched the manifest. There are 803 chunks and 2,409 vectors. See [active-index evidence](../analysis/out/test_logs/live_active_manifest.json) and [database measurements](../analysis/out/db_stats.md).
- **Acceptance audit:** [39 PASS, 2 PARTIAL](../SELF_AUDIT.md). See [REPORT.md](../REPORT.md) for the remaining limitations.
- **Judged benchmark:** [Merged relevance labels](../bench/qrels.csv), [summary](../bench/results/summary.md), and [slices](../bench/results/slices.csv) cover 21 queries and five configurations. MiniLM led on nDCG@10.
- **Live agent:** The [NVIDIA comparison](../bench/results/agent_vs_search.md) exercised the real provider on five approved questions. The historical scripted comparison is still available as a test artifact.

## Resume here

1. To enable the local web agent, set a valid `LLM_API_KEY` in the ignored `.env` and recreate the API service. The benchmark ran with an ephemeral credential supplied to the one-off container.
2. Review the final report and published revision before submitting. Preserve Docker volumes and keep credentials and model weights outside Git.
