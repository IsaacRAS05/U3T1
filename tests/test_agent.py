"""Check the agent protocol with scripted provider replies and no network."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.agent import ask

CITATION = "[fixture.txt · chunk 0 (#10)]"
ROW = dict(filename="fixture.txt", document_id="fixture", chunk_index=0, chunk_id=10,
           text="The reading room opens at 8 a.m.", score=0.88)


def tool_call(name="search_corpus", arguments='{"query":"reading room hours"}'):
    return SimpleNamespace(id="search", function=SimpleNamespace(name=name, arguments=arguments))


def reply(content=None, calls=None):
    message = Mock(content=content, tool_calls=calls)
    message.model_dump.return_value = {"role": "assistant", "content": content}
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class AgentTests(unittest.TestCase):
    def invoke(self, replies, *, rows=None, limit="4"):
        with patch.dict(os.environ, {"LLM_API_KEY": "", "AGENT_MAX_TOOL_CALLS": limit}), \
                patch("app.agent.search", return_value=[ROW] if rows is None else rows) as search:
            histories = []

            def provider(**options):
                histories.append({**options, "messages": list(options["messages"])})
                return next(replies)

            client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=provider)))
            result = ask(None, "Reading room hours?", client)
        return result, histories, search.call_count

    def test_uncited_direct_answer_is_withheld(self):
        result, _, called = self.invoke(iter([reply("8 a.m.")]))
        self.assertEqual(called, 0)
        self.assertFalse(result["citations_valid"])

    def test_one_or_two_searches_then_valid_citation(self):
        for count in (1, 2):
            with self.subTest(searches=count):
                answers = [reply(calls=[tool_call()]) for _ in range(count)]
                answers.append(reply(CITATION))
                result, histories, called = self.invoke(iter(answers))
                self.assertTrue(result["citations_valid"])
                self.assertEqual(called, count)
                self.assertEqual(len(result["trace"]), count)
                self.assertEqual(histories[-1]["messages"][-1]["role"], "tool")

    def test_forces_final_answer_at_tool_cap(self):
        _, histories, called = self.invoke(iter([reply(calls=[tool_call(), tool_call()]), reply(CITATION)]), limit="1")
        self.assertEqual(called, 1)
        self.assertNotIn("tools", histories[-1])
        self.assertEqual(histories[-1]["messages"][-1]["role"], "user")

    def test_rejects_malformed_unknown_and_empty_searches(self):
        for call, expected in [(tool_call(arguments="["), "Expecting"),
                               (tool_call("other"), "Unknown tool"),
                               (tool_call(), "No active passages")]:
            with self.subTest(expected=expected):
                result, history, _ = self.invoke(iter([reply(calls=[call]), reply("No evidence")]), rows=[])
                self.assertIn(expected, history[-1]["messages"][-1]["content"])
                self.assertFalse(result["citations_valid"])

    def test_rejects_forged_reference_alongside_valid_reference(self):
        forged = "[other.txt · chunk 1 (#20)]"
        result, _, _ = self.invoke(iter([reply(calls=[tool_call()]), reply(CITATION + " " + forged)]))
        self.assertFalse(result["citations_valid"])
        self.assertEqual(result["invalid_citations"], [forged])
        self.assertEqual(result["citations"], [])
