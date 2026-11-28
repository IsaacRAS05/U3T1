"""Offline regression checks for the pipeline and benchmark conventions."""
import unittest
from unittest.mock import patch
import numpy as np

from app.chunking import chunks
from app.embedding.encoder import encode_documents, encode_queries
from app.search import search_sql
from bench.merge_judgments import agreement
from bench.score import metrics


class RecordingModel:
    def encode(self, values, **options):
        self.values, self.options = values, options
        return np.ones((len(values), 1))


class RetrievalTests(unittest.TestCase):
    def test_role_prefixes(self):
        recorder = RecordingModel()
        cases = {"own": ("", ""), "sym": ("", ""), "e5": ("query: ", "passage: "),
                 "e5_swapped": ("passage: ", "query: "), "e5_noprefix": ("", "")}
        with patch("app.embedding.encoder.model", return_value=recorder):
            for key, (query, passage) in cases.items():
                encode_queries(key, [" x\n y "])
                self.assertEqual(recorder.values, [query + "x y"])
                encode_documents(key, [" x\n y "])
                self.assertEqual(recorder.values, [passage + "x y"])
                self.assertTrue(recorder.options["normalize_embeddings"])

    def test_offsets_progress_and_bounds(self):
        with patch("app.chunking.count_tokens", side_effect=lambda _, s: 2 + len(s)):
            for content in ["", "   ", "á"*520, "hello world "*200]:
                result = list(chunks(content, "hash"))
                self.assertEqual(result,list(chunks(content,"hash")))
                for index, piece in enumerate(result):
                    self.assertEqual(content[piece["char_start"]:piece["char_end"]], piece["text"])
                    self.assertEqual(piece["chunk_index"], index)
                    self.assertLessEqual(len(piece["text"])+2,112)
                if content.strip():
                    self.assertEqual(result[0]["char_start"],0)
                    self.assertEqual(result[-1]["char_end"],len(content.rstrip()))

    def test_graded_metrics(self):
        hits=[{"chunk_uid":k} for k in "abc"]
        result=metrics(hits,{"a":0,"b":2,"c":1})
        self.assertEqual(result["mrr@10"],0.5)
        self.assertEqual(result["hit@1"],0)
        self.assertEqual(result["recall@5"],1)
        self.assertLess(result["ndcg@10"],1)
        with self.assertRaises(ValueError):
            metrics(hits,{"a":0})


    def test_search_uses_only_registered_tables_and_filters_lifecycle(self):
        for key in ("own", "sym", "e5"):
            sql = search_sql(key)
            self.assertIn(f"FROM embeddings_{key}", sql)
            self.assertIn("d.is_active", sql)
            self.assertIn("COMPLETED", sql)
            self.assertNotIn("d.is_active", search_sql(key, active_only=False))
        with self.assertRaises(ValueError):
            search_sql("e5_swapped")

    def test_judge_agreement(self):
        first = dict(a="0", b="1", c="2", d="2")
        second = dict(a="0", b="1", c="1", d="2")
        observed, kappa = agreement(first, second)
        self.assertEqual(observed, 0.75)
        self.assertAlmostEqual(kappa, 7 / 11)


if __name__=="__main__":
    unittest.main()
