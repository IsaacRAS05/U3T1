# Human relevance judgments

Approve at least 20 answerable English questions in `queries.csv` and record any edits before generating the pool. Non-answerable questions belong in the agent comparison. The pool builder verifies the active tutorial chapters against the recorded release manifest, freezes the passage set and retrieves ten results per question for all five configurations. It takes up to eight candidates from each configuration, removes duplicates and adds up to three random passages. The generated sheet shuffles candidates and hides the originating models.

Two team members should independently grade copies of the same unmodified sheet. Use 0 for irrelevant, 1 for partially answers and 2 for answers the question. Keep the passages and query text unchanged. Record names and time spent. The merge tool checks that both copies match the frozen pool and reports raw agreement, Cohen's κ and the number of conflicts. Resolve disagreements through discussion, with a third team member as tie-breaker. Supply a CSV with `query_id,chunk_uid,relevance` for every conflict and keep the two original grades in `qrels.csv`.

Final scoring checks hashes of the approved questions, frozen passages, rankings and judging results. Regenerate the pool if the questions, documents, chunking or model configurations change. Graded nDCG@10 is the headline metric. Recall@5, Recall@10, Hit@1 and MRR@10 use relevance grades 1 and 2. The denominator of recall is the number of known relevant passages in the pool. Passages outside the pool are treated as unjudged and receive zero gain. Pooling can miss relevant material none of the systems retrieved.

The current checkout has draft questions. Team approval and judgments are pending.
