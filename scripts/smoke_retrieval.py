"""Exercise upload, vector search and lifecycle against a running local API."""
import json
import time
import uuid
from pathlib import Path
import httpx


def main():
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=240, trust_env=False) as client:
        name = f"smoke-{uuid.uuid4()}.txt"
        query = "What time does the East Reading Room open?"
        data = Path("tests/fixtures/library_hours.txt").read_bytes()
        response = client.post("/documents/upload", files={"file":(name,data,"text/plain")},data={"priority":"high"})
        response.raise_for_status()
        job = response.json()["job_id"]
        path = "/documents/" + job
        evidence = {"job_id":job, "stages":[], "models":{}}
        deadline = time.monotonic()+1800
        try:
            while time.monotonic() < deadline:
                r=client.get(path+"/status")
                r.raise_for_status()
                status=r.json()
                if status["stage"] not in evidence["stages"]:
                    evidence["stages"].append(status["stage"])
                if status["status"]=="FAILED":
                    raise RuntimeError(status["error_message"])
                if status["status"]=="COMPLETED":
                    break
                time.sleep(2)
            else:
                raise TimeoutError("Test document was not indexed")
            def results(model):
                response=client.post("/search",json=dict(query=query,model=model,k=10))
                response.raise_for_status()
                return [r for r in response.json()["results"] if r["document_id"]==job]
            for model in ("own","sym","e5"):
                hits=results(model)
                assert hits, model
                evidence["models"][model]=hits[0]["score"]
            before=client.get("/stats").json()
            client.post(path+"/deactivate").raise_for_status()
            assert not results("e5")
            client.post(path+"/activate").raise_for_status()
            assert results("e5") and client.get("/stats").json()["vectors"]==before["vectors"]
        finally:
            client.delete(path).raise_for_status()
        after=client.get("/stats").json()
        assert client.get(path+"/status").status_code==404
        assert all(after["vectors"][k] < before["vectors"][k] for k in before["vectors"])
        evidence.update(after_deletion=after,status="PASS")
        Path("analysis/out/retrieval_smoke.json").write_text(json.dumps(evidence,indent=2)+"\n")
        print(evidence)


if __name__ == "__main__":
    main()
