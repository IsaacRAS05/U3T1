"""Exercise the scoring gate without writing any final benchmark results."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from bench import score


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class BenchmarkTests(unittest.TestCase):
    def test_scoring_requires_frozen_inputs_and_writes_all_five_configurations(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            results = root / "results"
            results.mkdir()
            queries = [dict(query_id=f"Q{i}", text=f"Fixture question {i}", lang="en",
                            length_bucket="short", qtype="keyword", answerable="true", status="APPROVED")
                       for i in range(20)]
            score.write(root / "queries.csv", queries)
            score.write(root / "qrels.csv",
                        [dict(query_id=q["query_id"], chunk_uid="fixture", relevance=2) for q in queries])
            score.write(results / "rankings.csv", [
                dict(config=config, query_id=q["query_id"], rank=1, chunk_uid="fixture", score=1.0)
                for config in ("own", "sym", "e5", "e5_noprefix", "e5_swapped")
                for q in queries
            ])
            (root / "chunks.jsonl").write_text('{"chunk_uid":"fixture"}\n')
            (root / "judging_pool_fixture.csv").write_text("fixture\n")
            run = dict(query_sha256=digest(root / "queries.csv"),
                       chunk_sha256=digest(root / "chunks.jsonl"), rankings_sha256=digest(results / "rankings.csv"),
                       judging_sheet="judging_pool_fixture.csv",
                       judging_sheet_sha256=digest(root / "judging_pool_fixture.csv"))
            (results / "run.json").write_text(json.dumps(run))
            (results / "judging.json").write_text(json.dumps({
                "judging_sheet_sha256": run["judging_sheet_sha256"],
                "qrels_sha256": digest(root / "qrels.csv"),
            }))
            with patch.object(score, "ROOT", root):
                score.main()
                summary = score.read(results / "summary.csv")
                self.assertEqual(len(summary), 5)
                self.assertEqual({row["ndcg@10"] for row in summary}, {"1.0"})
                self.assertEqual(len(score.read(results / "per_query.csv")), 100)
                (root / "chunks.jsonl").write_text("")
                with self.assertRaisesRegex(ValueError, "chunks.jsonl changed"):
                    score.main()
