"""Bounded search tool loop for an OpenAI-compatible chat-completions endpoint."""
import json
import os
import re
from time import perf_counter
from pathlib import Path
from app.search import search

PROMPT = Path(__file__).with_name("prompt.txt").read_text(encoding="utf-8").strip()
TOOL = {"type": "function", "function": {"name": "search_corpus", "description": "Search active documents with a specific, self-contained query in the language of the collection.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                       "required": ["query"], "additionalProperties": False}}}


def settings():
    return {
        "model": os.getenv("LLM_MODEL") or None,
        "enabled": bool(os.getenv("LLM_MODEL") and os.getenv("LLM_API_KEY")),
        "temperature": float(os.getenv("AGENT_TEMPERATURE", "0")),
        "max_tool_calls": int(os.getenv("AGENT_MAX_TOOL_CALLS", "4")),
        "top_k": int(os.getenv("AGENT_TOP_K", "5")),
        "retrieval_model": os.getenv("AGENT_RETRIEVAL_MODEL") or "own",
        "max_output_tokens": 700,
        "request_timeout_seconds": 45,
        "max_retries": 1,
        "system_prompt": PROMPT,
    }


def ask(db, question, client=None):
    start = perf_counter()
    cfg = settings()
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    if client is None and not cfg["enabled"]:
        raise ValueError("Configure LLM_MODEL and LLM_API_KEY in .env to enable the agent")
    if client is None:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.getenv("LLM_BASE_URL") or None,
                        timeout=cfg["request_timeout_seconds"], max_retries=cfg["max_retries"])
    history = [{"role": "system", "content": PROMPT}, {"role": "user", "content": question}]
    trace = []
    valid = {}
    limit = cfg["max_tool_calls"]
    calls = 0
    while True:
        allowed = calls < limit
        options = {"tools": [TOOL], "tool_choice": "auto"} if allowed else {}
        response = client.chat.completions.create(model=cfg["model"] or "offline-test", messages=history,
                                                  temperature=cfg["temperature"],
                                                  max_tokens=cfg["max_output_tokens"], **options)
        tokens = getattr(response, "usage", None)
        if tokens is not None:
            for key in usage:
                usage[key] += getattr(tokens, key, 0) or 0
        message = response.choices[0].message
        if not message.tool_calls or not allowed:
            answer = message.content or ""
            references = set(re.findall(r"\[[^\[\]\n]* · chunk [^\[\]\n]+\]", answer))
            invalid = sorted(references - valid.keys())
            verified = bool(references and not invalid)
            if not verified:
                answer = "I could not verify a cited answer from the retrieved passages."
            return {"answer": answer, "trace": trace, "citations_valid": verified,
                    "invalid_citations": invalid, "usage": usage, "settings": cfg,
                    "latency_ms": (perf_counter() - start) * 1000,
                    "citations": [valid[cite] for cite in sorted(references)] if verified else []}
        history.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            result = "Tool-call limit reached"
            if calls < limit:
                calls += 1
                try:
                    if call.function.name != "search_corpus":
                        raise ValueError("Unknown tool")
                    query = json.loads(call.function.arguments)["query"]
                    if not isinstance(query, str) or not 0 < len(query.strip()) <= 4000:
                        raise ValueError("Invalid search query")
                    rows = search(db, query, cfg["retrieval_model"], cfg["top_k"])
                    passages = []
                    for row in rows:
                        cite = f"[{row['filename']} · chunk {row['chunk_index']} (#{row['chunk_id']})]"
                        valid[cite] = dict(citation=cite, document_id=str(row["document_id"]),
                                           chunk_index=row["chunk_index"])
                        passages.append(dict(citation=cite, text=row["text"], score=row["score"]))
                    trace.append(dict(query=query, sources=[p["citation"] for p in passages],
                                      scores=[p["score"] for p in passages]))
                    result = json.dumps(passages) if passages else "No active passages matched the query."
                except (KeyError, ValueError, TypeError) as error:
                    result = str(error)
            history.append({"role": "tool", "tool_call_id": call.id, "content": result})
        if calls >= limit:
            history.append({"role": "user", "content": "Answer now using only the retrieved evidence."})
