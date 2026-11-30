"""Grade the blind pool with a disclosed, deterministic rubric; never create human qrels."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from analysis import slices
from bench import score

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results/PROVISIONAL_rubric"
SOURCE = "provisional_rubric"
# Full credit requires each evidence pattern; partial credit requires at least one.
# Match only in the reviewed source chapter. Patterns are proxies, not semantic labels.
RULES = {
    "Q001": ("venv", r"python(?:3)? -m venv", r"creat\w+|tutorial-env"),
    "Q002": ("venv", r"pip freeze", r"pip install -r"),
    "Q003": ("controlflow", r"evaluated only once|subsequent calls", r"mutable|list|l=\[\]"),
    "Q004": ("controlflow", r"keyword.only|keyword args only", r"\*"),
    "Q005": ("controlflow", r"else", r"no break|without (?:executing|encountering|a) [^.!?]{0,35}break|break (?:did not|does not)"),
    "Q006": ("datastructures", r"\bsort\b|in place", r"return\w* ['\"]?none"),
    "Q007": ("datastructures", r"\bitems\(\)", r"key and (?:corresponding )?value|for k, v"),
    "Q008": ("datastructures", r"collections\.deque|from collections import deque", r"\bqueue\b|popleft\("),
    "Q009": ("floatingpoint", r"\b0\.1\b|1/10", r"binary|represent\w*|approximat\w*|not yield exactly 0\.3"),
    "Q010": ("floatingpoint", r"math\.isclose\(", r"compar\w+|0\.3|close"),
    "Q011": ("inputoutput", r"json\.dump\(", r"json\.load\("),
    "Q012": ("inputoutput", r"with open\(|with keyword", r"clos\w+|exception"),
    "Q013": ("errors", r"\braise\b", r"\bfrom (?:exc|original_exc|the original)|direct cause"),
    "Q014": ("errors", r"finally", r"return value|return statement|before the .*? completes|before leaving"),
    "Q015": ("modules", r"__name__\s*==\s*['\"]__main__['\"]", r"script|import"),
    "Q016": ("modules", r"sys\.path", r"initializ\w+|built.in|pythonpath|director\w+"),
    "Q017": ("classes", r"list|tricks|mutable", r"shared|class variable"),
    "Q018": ("classes", r"\byield\b", r"suspend\w*|resum\w*|generator\w*|save\w*.*state"),
    "Q019": ("stdlib", r"sys\.argv", r"argument\w*|python .*\.py"),
    "Q020": ("stdlib", r"\bglob\b", r"wildcard\w*|glob\.glob|directory"),
    "Q023": ("datastructures", r"\bappend\(", r"\bpop\("),
}


def grade(qid, filename, text):
    chapter, *patterns = RULES[qid]
    if filename != f"python-3.13.9-{chapter}.txt":
        return 0, []
    passage = " ".join(text.split()).lower()
    hits = [match.group() for pattern in patterns if (match := re.search(pattern, passage))]
    return (2 if len(hits) == len(patterns) else int(bool(hits))), hits


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rankings = ROOT / "results"
    run = json.loads((rankings / "run.json").read_text())
    sheet = ROOT / run["judging_sheet"]
    if sha(sheet) != run["judging_sheet_sha256"]:
        raise ValueError("Blind pool hash mismatch")
    approved = {r["query_id"] for r in score.read(ROOT / "queries.csv")
                if r["status"] == "APPROVED" and r["answerable"].lower() == "true"}
    if approved != RULES.keys():
        raise ValueError("Rubric does not cover the approved set exactly")
    rows = []
    seen = set()
    for row in score.read(sheet):
        key = row["query_id"], row["chunk_uid"]
        if key in seen or row["relevance"]:
            raise ValueError("Expected unique, blank rows in the frozen pool")
        seen.add(key)
        relevance, hits = grade(key[0], row["filename"], row["text"])
        rows.append(dict(query_id=key[0], chunk_uid=key[1], relevance=relevance,
                         label_source=SOURCE, matched_text=json.dumps(hits)))

    with TemporaryDirectory() as name:
        root = Path(name)
        bench = root / "bench"
        results = bench / "results"
        results.mkdir(parents=True)
        for path in (ROOT / "queries.csv", ROOT / "chunks.jsonl", sheet):
            copyfile(path, bench / path.name)
        for file in ("run.json", "rankings.csv"):
            copyfile(rankings / file, results / file)
        qrels = bench / "qrels.csv"
        score.write(qrels, rows)
        metadata = {
            "label_source": SOURCE, "human_judges": 0, "agreement": None,
            "judging_sheet_sha256": sha(sheet), "qrels_sha256": sha(qrels),
            "query_sha256": run["query_sha256"], "rankings_sha256": run["rankings_sha256"],
            "chunk_sha256": run["chunk_sha256"], "rubric_code_sha256": sha(Path(__file__)),
            "label_counts": dict(sorted(Counter(r["relevance"] for r in rows).items())),
            "full_credit_queries": sorted({r["query_id"] for r in rows if r["relevance"] == 2}),
        }
        (results / "judging.json").write_text(json.dumps(metadata, indent=2) + "\n")
        score.main(bench, provisional=True)
        slices.main(root)
        OUT.mkdir(exist_ok=True)
        copyfile(qrels, OUT / "rubric_labels.csv")
        for file in ("judging.json", "per_query.csv", "summary.csv", "summary.md", "slices.csv",
                     "e5_wrong_cost.csv", "e5_wrong_summary.csv", "failure_candidates.json"):
            copyfile(results / file, OUT / file)
        print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
