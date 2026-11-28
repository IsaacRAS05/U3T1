# Human relevance judgments

Review the English queries in queries.csv. Record approval or edits before final scoring. Run the pool builder against the completed tutorial index. For each query it pools the first eight hits from each of five configurations, removes duplicates and adds up to three randomly selected passages. The sheet shuffles the candidates and hides which systems retrieved them.

Two team members should independently copy the same generated sheet and mark each passage 0 (irrelevant), 1 (partially answers), or 2 (answers the question). Record judge names, sheet identifier, row count and time spent. Discuss disagreements, recording both original scores and the agreed grade in qrels.csv. Rebuild the judging pool if the queries, documents or chunking change.

Use graded nDCG@10 as the primary metric because programmers benefit from finding a complete answer near the top. Report reciprocal rank at ten and recall at five and ten using grades of one or two as relevant. Pooling can miss relevant passages that none of the systems retrieved.
