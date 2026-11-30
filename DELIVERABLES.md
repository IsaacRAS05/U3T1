# U3T01 · DATA 9B submission index

| Deliverable in the assignment | Files | Status |
| --- | --- | --- |
| 1. Code, Compose with pgvector, async ingestion, web UI, tool-calling agent and pinned dependencies | [README](README.md), [Compose](docker-compose.yaml), [Dockerfile](dockerfile), [requirements](requirements.txt), [application](app/), [acceptance evidence](SELF_AUDIT.md) | Stack, ingestion, three-model search and NVIDIA tool calling verified. |
| 2. Labeled query set and judging protocol | [Approved queries](bench/queries.csv), [protocol](bench/protocol.md), [merged judgments](bench/qrels.csv), [label metadata](bench/results/judging.json) | 21 approved queries, 514 blinded pairs graded by each reviewer. Reviewer names omitted. |
| 3. One table covering every model/configuration | [Markdown table](bench/results/summary.md), [CSV table](bench/results/summary.csv), [per-query results](bench/results/per_query.csv) | Human-judged results across five configurations. |
| 4. Direct search vs. cited agent, at least five questions | [Five live comparisons](bench/results/agent_vs_search.md), [responses, direct hits and traces](bench/results/agent_comparison.json) | NVIDIA model with MiniLM retrieval; report explains three validated answers and two fallbacks. |
| 5. Report with team names, chunking, schema, Part 6 analysis, agent settings and failures | [PDF](report/U3T01-DATA9B-Report.pdf), [Markdown](report/REPORT.md), [audit](SELF_AUDIT.md), [checkpoint](docs/CHECKPOINT.md) | Final measurements and observed limitations. |

## Reproduce and finish

1. Follow [README](README.md) to start the stack. Recreate the release-pinned corpus and provision the pinned model assets locally. The [corpus manifest](analysis/out/corpus_manifest.json) and [database evidence](analysis/out/db_stats.md) identify the evaluated index.
2. Recalculate the published benchmark with `bench.score` and `analysis.slices`, preserving the frozen pool, ranks and merged judgments. See [run.json](bench/results/run.json) for their provenance.
3. To repeat live comparisons, configure your own provider key in local `.env` and use the model and retrieval settings reported above.

Keep `.env`, credentials, model weights, caches, raw corpus downloads and Docker volumes outside the submission. The blank sheet is an evaluation input, not a graded artifact.

The frozen passages and benchmark excerpts are reformatted and segmented extracts from the [Python 3.13.9 tutorial](https://docs.python.org/release/3.13.9/tutorial/). See the accompanying [Python documentation license and copyright notices](docs/PYTHON-DOCS-LICENSE.txt).
