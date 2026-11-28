"""Upload the selected public collection and wait for successful indexing."""
import argparse
import json
import time
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]


def registry(client):
    jobs = []
    while True:
        response = client.get("/api/v1/documents", params={"limit": 100, "offset": len(jobs)})
        response.raise_for_status()
        page = response.json()
        jobs.extend(page["jobs"])
        if not page["jobs"] or len(jobs) >= page["total"]:
            return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=int, default=7200)
    args = parser.parse_args()
    ids = {}
    with httpx.Client(base_url=args.url, timeout=60, trust_env=False) as client:
        existing = {j["filename"]: j for j in registry(client)}
        for path in sorted((ROOT / "corpus/python-tutorial").glob("*.txt")):
            # Use source-specific filenames so similarly named user uploads stay distinct.
            name = "python-3.13.9-" + path.name
            if name in existing:
                ids[name] = existing[name]["job_id"]
                continue
            r = client.post("/api/v1/documents/upload", files={"file": (name, path.read_bytes(), "text/plain")})
            r.raise_for_status()
            ids[name] = r.json()["job_id"]
        if len(ids) != 16:
            raise ValueError("Expected all 16 tutorial chapters")
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            rows = [j for j in registry(client) if ids.get(j["filename"]) == j["job_id"]]
            failures = [j for j in rows if j["status"] == "FAILED"]
            if failures:
                raise RuntimeError(failures)
            done = sum(j["status"] == "COMPLETED" for j in rows)
            print(f"{done}/{len(ids)} indexed", flush=True)
            if done == len(ids):
                (ROOT / "analysis/out/ingestion.json").write_text(json.dumps(rows, indent=2) + "\n")
                return
            time.sleep(15)
        raise TimeoutError("Corpus ingestion still in progress")


if __name__ == "__main__":
    main()
