"""Exercise the production tool loop with scripted provider replies and live pgvector search."""
import json
from types import SimpleNamespace as NS

from app.agent import ask, settings
from app.database import SessionLocal
from app.search import search
from bench.provisional import ROOT, grade
from bench.score import read

OUT = ROOT / "results/PROVISIONAL_agent"
REFORMULATIONS = {
    "Q001": "creating virtual environments python -m venv",
    "Q003": "default argument evaluated only once mutable list subsequent calls",
    "Q009": "binary floating point representation error 0.1 0.3",
    "Q013": "exception chaining raise from exc direct cause",
    "Q018": "generator yield resume state suspended execution",
}
UNANSWERABLE = "What is the Wi-Fi password at the campus library?"


class Message(NS):
    def model_dump(self, **_):
        return {"role": "assistant", "tool_calls": [
            {"id": call.id, "type": "function", "function": vars(call.function)}
            for call in self.tool_calls
        ]}


class ScriptedProvider:
    def __init__(self, qid, question):
        self.qid, self.question = qid, question
        self.chat = NS(completions=NS(create=self.create))

    def create(self, *, messages, **options):
        tools = [m for m in messages if m["role"] == "tool"]
        candidates = []
        for tool in tools:
            try:
                candidates.extend(json.loads(tool["content"]))
            except json.JSONDecodeError:
                continue
        best = None
        if self.qid is not None:
            for passage in candidates:
                filename = passage["citation"].split(" · chunk ", 1)[0][1:]
                value, _ = grade(self.qid, filename, passage["text"])
                if value and (best is None or value > best[0]):
                    best = value, passage
        if options.get("tools") and (not tools or (len(tools) == 1 and self.qid and (not best or best[0] < 2))):
            query = self.question if not tools else REFORMULATIONS[self.qid]
            call = NS(id=f"search-{len(tools)}", function=NS(name="search_corpus", arguments=json.dumps({"query": query})))
            message = Message(content=None, tool_calls=[call])
        else:
            content = None
            if best:
                passage = best[1]
                content = f'Retrieved excerpt:\n\n{passage["text"].strip()}\n\n{passage["citation"]}'
            message = Message(content=content, tool_calls=[])
        return NS(choices=[NS(message=message)])


def main():
    cfg = settings()
    questions = {row["query_id"]: row["text"] for row in read(ROOT / "queries.csv")
                 if row["status"] == "APPROVED" and row["query_id"] in REFORMULATIONS}
    if questions.keys() != REFORMULATIONS.keys():
        raise ValueError("Expected all five approved smoke questions")
    runs = []
    with SessionLocal() as db:
        for qid, question in [*questions.items(), (None, UNANSWERABLE)]:
            timing = {}
            direct = search(db, question, cfg["retrieval_model"], cfg["top_k"], timings=timing)
            simulation = ask(db, question, ScriptedProvider(qid, question))
            if not direct or not simulation["trace"]:
                raise ValueError("Expected a live, populated search index")
            if qid is None:
                assert not simulation["citations"] and not simulation["citations_valid"]
            runs.append(dict(query_id=qid, question=question, direct=[dict(hit) for hit in direct],
                             direct_timing=timing, agent=simulation))
    if not any(run["agent"]["citations_valid"] for run in runs):
        raise ValueError("Simulation did not exercise citation validation")
    OUT.mkdir(exist_ok=True)
    (OUT / "comparison.json").write_text(json.dumps({"provider": "scripted_local", "live_provider": False,
        "retrieval_model": cfg["retrieval_model"], "runs": runs}, default=str, indent=2) + "\n")
    lines = ["# Provisional agent comparison — scripted provider", "",
             "Searches used the live index. The script selects exact excerpts with a question-specific rubric; no LLM generated these responses.", ""]
    for run in runs:
        agent = run["agent"]
        lines.extend([f'## {run["query_id"] or "Control"}: {run["question"]}', "",
                      f'Direct first result: `{run["direct"][0]["filename"]}` · chunk {run["direct"][0]["chunk_index"]}.', "",
                      f'Tool calls: {len(agent["trace"])}. Citation validated: {agent["citations_valid"]}.', "",
                      agent["answer"], ""])
    (OUT / "comparison.md").write_text("\n".join(lines))
    print(json.dumps({"provider": "scripted_local", "cases": len(runs),
                      "valid_citations": sum(run["agent"]["citations_valid"] for run in runs),
                      "second_searches": sum(len(run["agent"]["trace"]) > 1 for run in runs),
                      "abstention_control": not runs[-1]["agent"]["citations_valid"]}))


if __name__ == "__main__":
    main()
