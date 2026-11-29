# Run U3T01 from GitHub

Use Git, Python 3.11+, Docker Engine and Compose v2. Keep several GB free for Docker images, caches and persistent volumes. The three model weight files alone total approximately 1.64 GB.

```sh
git clone --branch u3t01 --single-branch https://github.com/IsaacRAS05/U3T1.git
cd U3T1
cp -n .env.example .env
python3 -m scripts.prepare_own_model
docker compose up --build -d --wait
docker compose run --rm --no-deps api python -m scripts.prepare_pretrained
```

Open [the dashboard](http://127.0.0.1:8000). The checkpoint scripts download the public, pinned [team SimSCE](https://huggingface.co/Elpapudex/SimSCE_supervised_full/tree/28285c2e67967644d8482b8b0dc95b1da23dc8fa), [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and [multilingual E5](https://huggingface.co/intfloat/multilingual-e5-base/tree/d128750597153bb5987e10b1c3493a34e5a4502a). Weights stay in the local cache and the named Hugging Face Docker volume. Upload and search do not require an account or API key.

To verify the three-model search and lifecycle:

```sh
docker compose run --rm --no-deps api python -m unittest discover -s tests -v
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out api \
  python -m scripts.smoke_retrieval --url http://api:8000
```

To recreate the public tutorial collection rather than upload your own files:

```sh
python3 -m scripts.prepare_corpus
docker compose run --rm --no-deps -v ./corpus:/app/corpus:ro -v ./analysis/out:/app/analysis/out api \
  python -m scripts.ingest_corpus --url http://api:8000
docker compose run --rm --no-deps -v ./analysis/out:/app/analysis/out:ro api \
  python -m scripts.verify_live_index manifest
```

For live cited answers, configure `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` in the ignored `.env` and recreate the API with `docker compose up -d api`. Keep credentials and model weights out of Git.
