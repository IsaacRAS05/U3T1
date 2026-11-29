# U3T01 · DATA 9B submission index

Start with the [grading walkthrough](docs/GRADING.md) for the exact PDF sections and verification steps. The full [acceptance audit](SELF_AUDIT.md) uses the original internal AC-01–AC-41 checklist.

| Deliverable in the assignment | Files | Status |
| --- | --- | --- |
| 1. Code, Compose with pgvector, async ingestion, web UI, tool-calling agent and pinned dependencies | [README](README.md), [Compose](docker-compose.yaml), [Dockerfile](dockerfile), [requirements](requirements.txt), [application](app/), [acceptance evidence](SELF_AUDIT.md) | Stack, ingestion and three-model search verified. External agent provider still needs verification (deliverable 4). |
| 2. Labeled query set and judging protocol | [Approved queries](bench/queries.csv), [protocol](bench/protocol.md), [automatic labels](bench/results/PROVISIONAL_rubric/rubric_labels.csv), [label provenance](bench/results/PROVISIONAL_rubric/judging.json) | 21 queries approved; 514 pairs labeled by an automatic rubric. No human grades or inter-judge agreement. |
| 3. One table covering every model/configuration | [Markdown table](bench/results/PROVISIONAL_rubric/summary.md), [CSV table](bench/results/PROVISIONAL_rubric/summary.csv), [per-query results](bench/results/PROVISIONAL_rubric/per_query.csv) | Provisional: actual rankings for `own`, `sym`, `e5`, `e5_noprefix` and `e5_swapped`, scored using automatic labels. |
| 4. Direct search vs. cited agent, at least five questions | [Six-case comparison](bench/results/PROVISIONAL_agent/comparison.md), [responses, direct hits and traces](bench/results/PROVISIONAL_agent/comparison.json) | Provisional: five approved questions and one negative control with a scripted provider over real search. The assignment calls for a real OpenAI-compatible API. |
| 5. Report with team names, chunking, schema, Part 6 analysis, agent settings and failures | [PDF](report/U3T01-DATA9B-Report.pdf), [Markdown](report/REPORT.md), [audit](SELF_AUDIT.md), [checkpoint](docs/CHECKPOINT.md) | Report distinguishes measured system behavior, provisional evaluation, and remaining evidence. Confirm the author spellings before submitting. |

## Reproduce and finish

1. Follow [README](README.md) to start the stack. Recreate the release-pinned corpus and provision the pinned model assets locally. The [corpus manifest](analysis/out/corpus_manifest.json) and [database evidence](analysis/out/db_stats.md) identify the evaluated index.
2. Give two judges separate copies of the frozen blank sheet named in [run.json](bench/results/run.json) and the protocol only. Merge their returned grades, resolve disagreements and regenerate the benchmark table. Automatic labels stay provisional.
3. Configure the provider in local `.env`, run the live comparison and update the report with the actual model, cited answers and observations.

Keep `.env`, credentials, model weights, caches, raw corpus downloads and Docker volumes outside the submission. The blank sheet is an evaluation input, not a graded artifact.

The frozen passages and benchmark excerpts are reformatted and segmented extracts from the [Python 3.13.9 tutorial](https://docs.python.org/release/3.13.9/tutorial/). See the accompanying [Python documentation license and copyright notices](docs/PYTHON-DOCS-LICENSE.txt).
