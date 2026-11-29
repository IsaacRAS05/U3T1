"""Run priority, recovery or persistence checks on a dedicated Compose test project."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from time import monotonic, sleep
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "analysis/out/test_logs"
PRIORITIES = ("high", "normal", "low")


class Stack:
    def __init__(self, project, port):
        self.command = ["docker", "compose", "--project-name", project]
        ports = {name: str(port + offset) for offset, name in enumerate(
            ("API_PORT", "POSTGRES_PORT", "REDIS_PORT", "MINIO_PORT", "MINIO_CONSOLE_PORT", "FLOWER_PORT")
        )}
        self.env = dict(os.environ, **ports, WORKER_CONCURRENCY="1", REAPER_INTERVAL_SECONDS="2",
                        REAPER_STALE_SECONDS="20", REAPER_QUEUED_STALE_SECONDS="20")
        self.api = httpx.Client(base_url=f"http://127.0.0.1:{port}/api/v1", timeout=60, trust_env=False)
        self.jobs = []

    def compose(self, *args, debug_sleep=0):
        subprocess.run([*self.command, *args], cwd=ROOT, check=True,
                       env=dict(self.env, PIPELINE_DEBUG_SLEEP_SECONDS=str(debug_sleep)))

    def request(self, method, endpoint, **kwargs):
        response = self.api.request(method, endpoint, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else None

    def upload(self, priority="normal"):
        filename = f"verification-{uuid4()}.txt"
        source = (ROOT / "tests/fixtures/library_hours.txt").read_bytes()
        report = self.request("POST", "/documents/upload", data={"priority": priority},
                              files={"file": (filename, source, "text/plain")})
        self.jobs.append(report["job_id"])
        return report["job_id"]

    def status(self, job):
        return self.request("GET", f"/documents/{job}/status")

    def wait_job(self, job, predicate, timeout=1800):
        deadline = monotonic() + timeout
        while monotonic() < deadline:
            current = self.status(job)
            if predicate(current):
                return current
            if current["status"] == "FAILED":
                raise RuntimeError(current)
            sleep(1)
        raise TimeoutError(f"Timed out waiting for job {job}")

    def wait_complete(self, job):
        return self.wait_job(job, lambda row: row["status"] == "COMPLETED")

    def signature(self, job):
        code = """
import json
import sys
from uuid import UUID
from sqlalchemy import text
from app.database import SessionLocal
from app.embedding.encoder import REGISTRY
from app.models import DocumentJob
from app.storage import BUCKET_NAME, minio_client

job = UUID(sys.argv[1])
with SessionLocal() as db:
    record = db.get(DocumentJob, job)
    result = {"raw_object_bytes": minio_client.stat_object(BUCKET_NAME, record.file_key).size}
    result["chunks"] = db.execute(text(
        "SELECT id, ctid::text, xmin::text FROM chunks WHERE document_id=:job ORDER BY id"
    ), {"job": job}).all()
    for model in REGISTRY:
        result[model] = db.execute(text(
            f"SELECT e.chunk_id, e.ctid::text, e.xmin::text FROM embeddings_{model} e "
            "JOIN chunks c ON c.id=e.chunk_id WHERE c.document_id=:job ORDER BY e.chunk_id"
        ), {"job": job}).all()
    print(json.dumps({key: [list(row) for row in value] if isinstance(value, list) else value
                      for key, value in result.items()}))
"""
        output = subprocess.check_output([*self.command, "exec", "-T", "api", "python", "-c", code, job],
                                         cwd=ROOT, env=self.env)
        return json.loads(output)

    def verify_vectors(self, job):
        state = self.signature(job)
        ids = [row[0] for row in state["chunks"]]
        assert ids and len(ids) == len(set(ids))
        assert all([row[0] for row in state[key]] == ids for key in ("own", "sym", "e5"))
        return state


def priority(stack):
    stack.compose("stop", "worker")
    jobs = {stack.upload(name): name for name in reversed(PRIORITIES) for _ in range(3)}
    invalid = stack.api.post("/documents/upload", data={"priority": "urgent"},
                             files={"file": ("invalid.txt", b"fixture", "text/plain")})
    assert invalid.status_code == 422
    stack.compose("up", "-d", "worker")
    ordered = sorted((stack.wait_complete(job) for job in jobs), key=lambda row: row["started_at"])
    assert [jobs[row["job_id"]] for row in ordered] == [name for name in PRIORITIES for _ in range(3)]
    return {"invalid_priority_status": invalid.status_code, "start_order": ordered}


def persistence(stack):
    job = stack.upload()
    stack.wait_complete(job)
    before = stack.verify_vectors(job)
    stack.compose("down")
    stack.compose("up", "-d", "--wait", "--wait-timeout", "180")
    assert stack.status(job)["status"] == "COMPLETED"
    assert before == stack.signature(job)
    return before


def recovery(stack):
    def kill(job):
        stack.wait_job(job, lambda row: row["stage"] == "EMBEDDING_OWN")
        stack.compose("kill", "-s", "SIGKILL", "worker")

    stack.compose("up", "-d", "--force-recreate", "--no-deps", "worker", debug_sleep=90)
    job = stack.upload()
    kill(job)
    stack.wait_job(job, lambda row: row["status"] == "QUEUED", timeout=120)
    stack.compose("up", "-d", "--force-recreate", "--no-deps", "worker")
    assert stack.wait_complete(job)["attempts"] == 2
    recovered = stack.verify_vectors(job)

    stack.compose("up", "-d", "--force-recreate", "--no-deps", "worker", debug_sleep=90)
    exhausted = stack.upload()
    for attempt in range(3):
        kill(exhausted)
        expected = "FAILED" if attempt == 2 else "QUEUED"
        state = stack.wait_job(exhausted, lambda row: row["status"] == expected, timeout=120)
        if attempt < 2:
            stack.compose("up", "-d", "--no-deps", "worker", debug_sleep=90)
    assert state["attempts"] == 3 and "lease" in state["error_message"]

    stack.compose("stop", "redis")
    broker_job = stack.upload()
    assert stack.status(broker_job)["status"] == "QUEUED"
    stack.compose("up", "-d", "redis", "reaper")
    stack.compose("up", "-d", "--force-recreate", "--no-deps", "worker")
    stack.wait_complete(broker_job)
    return {"recovered_index": recovered, "exhausted": state, "broker_recovery": stack.verify_vectors(broker_job)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=("priority", "persistence", "recovery"))
    parser.add_argument("--project", required=True, help="Dedicated test project with a u3t01-test- prefix")
    parser.add_argument("--port", type=int, default=18000)
    args = parser.parse_args()
    if not args.project.startswith("u3t01-test-"):
        parser.error("Use a new project name starting with u3t01-test-")
    stack = Stack(args.project, args.port)
    log = LOGS / f"stack_{args.check}.json"
    LOGS.mkdir(parents=True, exist_ok=True)
    try:
        stack.compose("up", "-d", "--build", "--wait", "--wait-timeout", "180")
        checks = {"priority": priority, "persistence": persistence, "recovery": recovery}
        evidence = checks[args.check](stack)
        for job in stack.jobs:
            stack.request("DELETE", f"/documents/{job}")
    except Exception as error:
        log.write_text(json.dumps({"status": "FAIL", "error": str(error)}, indent=2) + "\n")
        print("RESULT: FAIL")
        raise
    else:
        log.write_text(json.dumps({"status": "PASS", "evidence": evidence}, indent=2) + "\n")
        print("RESULT: PASS")
    finally:
        stack.api.close()


if __name__ == "__main__":
    main()
