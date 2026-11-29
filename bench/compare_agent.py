"""Record five live direct-search and agent runs using the same retrieval settings."""
import csv
import json
from pathlib import Path
from time import perf_counter

from openai import OpenAIError

from app.agent import ask, settings
from app.database import SessionLocal
from app.search import search

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"


def main():
    cfg = settings()
    if not cfg["enabled"]:
        raise ValueError("Set LLM_MODEL and LLM_API_KEY in the local .env")
    with (ROOT / "queries.csv").open(newline="", encoding="utf-8") as stream:
        selected = [q for q in csv.DictReader(stream) if q["status"] == "APPROVED"][:5]
    if len(selected) < 5:
        raise ValueError("Approve five questions before running the live comparison")
    comparisons = []
    with SessionLocal() as db:
        for query in selected:
            timing = {}
            start = perf_counter()
            direct = search(db, query["text"], cfg["retrieval_model"], cfg["top_k"], timings=timing)
            timing["latency_ms"] = (perf_counter() - start) * 1000
            start = perf_counter()
            try:
                agent = ask(db, query["text"])
            except OpenAIError as error:
                agent = {"error_type": type(error).__name__}
            agent["latency_ms"] = (perf_counter() - start) * 1000
            comparisons.append({
                "query_id": query["query_id"], "question": query["text"],
                "direct_timing": timing, "direct": [
                    {key: row[key] for key in ("filename", "chunk_index", "chunk_id", "text", "score")}
                    for row in direct
                ], "agent": agent,
            })
    OUT.mkdir(exist_ok=True)
    (OUT / "agent_comparison.json").write_text(json.dumps({"settings": cfg, "runs": comparisons}, indent=2) + "\n")
    lines = ["# Direct search and live agent", "", "The runs below record system outputs. Compare answer quality against the cited passages.", ""]
    for run in comparisons:
        answer = run["agent"]
        lines.extend([f"## {run['query_id']} · {run['question']}", "",
                      f"- Direct search in {run['direct_timing']['latency_ms']:.1f} ms.",
                      f"- Agent run in {answer['latency_ms']:.1f} ms.",
                      f"- Search tool calls returning evidence {len(answer.get('trace', []))}.", ""])
        if answer.get("answer"):
            lines.extend([answer["answer"], "", "Direct results", ""])
            lines.extend(f"- {row['filename']} · chunk {row['chunk_index']} · {row['score']:.4f}"
                         for row in run["direct"])
        else:
            lines.append("Provider error " + answer["error_type"])
        lines.append("")
    (OUT / "agent_vs_search.md").write_text("\n".join(lines) + "\n")
    if any("error_type" in run["agent"] for run in comparisons):
        raise SystemExit("One or more agent calls failed. See agent_comparison.json.")


if __name__ == "__main__":
    main()
