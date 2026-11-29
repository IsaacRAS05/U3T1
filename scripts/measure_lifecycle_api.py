"""Measure user-visible lifecycle timings on temporary fixtures, not corpus rows."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter, sleep
from uuid import uuid4

import httpx


def collect(client, fixture):
    jobs = []
    samples = {}

    def timed(name, method, path, expected, **kwargs):
        start = perf_counter()
        response = client.request(method, path, **kwargs)
        samples[name] = (perf_counter() - start) * 1000
        response.raise_for_status()
        if response.status_code != expected:
            raise ValueError(f"Expected HTTP {expected}: {method} {path}")
        return response

    def upload(name, payload):
        response = timed(name, "POST", "/documents/upload", 202,
                         files={"file": (f"lifecycle-measurement-{uuid4()}.txt", payload, "text/plain")})
        path = f'/documents/{response.json()["job_id"]}'
        jobs.append(path)
        return path

    def terminal(path, expected):
        deadline = perf_counter() + 120
        while perf_counter() < deadline:
            response = client.get(path + "/status")
            response.raise_for_status()
            state = response.json()
            if state["status"] in ("COMPLETED", "FAILED"):
                if state["status"] != expected:
                    raise ValueError(state)
                return state
            sleep(0.1)
        raise TimeoutError(path)

    try:
        start = perf_counter()
        indexed = upload("upload_http_ms", fixture)
        state = terminal(indexed, "COMPLETED")
        samples["upload_to_completed_ms"] = (perf_counter() - start) * 1000
        timed("deactivate_http_ms", "POST", indexed + "/deactivate", 200)
        timed("reactivate_http_ms", "POST", indexed + "/activate", 200)
        timed("delete_http_ms", "DELETE", indexed, 204)
        if client.get(indexed + "/status").status_code != 404:
            raise ValueError("Deleted fixture still visible")
        jobs.remove(indexed)

        failed = upload("blank_upload_http_ms", b" \n \t\n")
        before = terminal(failed, "FAILED")
        start = perf_counter()
        timed("retry_http_ms", "POST", failed + "/retry", 202)
        after = terminal(failed, "FAILED")
        if before["started_at"] == after["started_at"] or not after["started_at"]:
            raise ValueError("Retry did not run a new attempt")
        samples["retry_to_failed_ms"] = (perf_counter() - start) * 1000
        return {"chunks": state["chunk_count"], "retry_error": after["error_message"], **samples}
    finally:
        for path in jobs:
            client.delete(path).raise_for_status()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, default=Path("analysis/out/lifecycle_api.json"))
    args = parser.parse_args()
    fixture = Path("tests/fixtures/library_hours.txt").read_bytes()
    with httpx.Client(base_url=args.url.rstrip("/") + "/api/v1", timeout=20, trust_env=False) as client:
        samples = [collect(client, fixture) for _ in range(3)]
    report = {"fixture_bytes": len(fixture), "poll_interval_ms": 100, "samples": samples,
              "median_ms": {key: median(sample[key] for sample in samples)
                            for key in samples[0] if key.endswith("_ms")}}
    output = json.dumps(report, indent=2) + "\n"
    args.output.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
