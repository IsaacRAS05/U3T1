# U3T01 · From Documents to Vector Search

**DATA 9B**  
Isaac Andrade, Elisabet Sulu, Rama Marin, Edgardo May, Ivan Martin

## Corpus and evaluation language

The collection contains all 16 English chapters of the Python 3.13.9 tutorial. We excluded the navigation index because it duplicates headings. Each chapter is a separate document, so search results can cite their source. The snapshot contains 36,941 whitespace-delimited words including code examples. The intended user is a programmer learning Python, and the benchmark questions are in English. The assignment measures retrieval within this single technical domain.

Run `python3 scripts/prepare_corpus.py` to reproduce the collection under `corpus/python-tutorial/`. The manifest records the release URL, archive checksum and individual document hashes. The preparation script places the upstream license alongside the collection.

## Evaluation status

The supplied SimSCE checkpoint passed the offline encoder check. Corpus retrieval scores, storage measurements, lifecycle tests, and the live agent comparison are pending.

## Retrieval and storage

The database stores each chunk's text, character offsets, ordinal position, and source document. Each encoder has a separate table with a fixed-dimension pgvector column. A float32 coordinate occupies four bytes, so the 384-dimensional MiniLM payload requires 1,536 bytes and each 768-dimensional payload requires 3,072 bytes before type and row overhead. Cascading foreign keys connect all three tables to the document through its chunks. Deactivation changes one document flag, which the exact cosine search checks. Reactivation reuses the stored vectors.

## Encoders and query conventions

The team encoder is the supervised SimSCE model based on English BERT and trained on SNLI. Offline verification produced a 768-dimensional vector with a 128-token window. The weather paraphrase scored 0.832 and the unrelated sentence scored 0.470. These are checkpoint sanity measurements. English MiniLM supplies the symmetric 384-dimensional baseline. Multilingual E5 supplies the asymmetric 768-dimensional baseline. Following its model card, we encode a user's question with the query prefix and stored chunks with the passage prefix. The evaluation includes both omitted and exchanged prefixes. All encoders return unit-length vectors.

## Agent configuration

The configurable OpenAI-compatible chat client uses temperature zero, up to four search calls and five results per call by default. It receives document and chunk references, and the server checks cited identifiers against the retrieved set. The complete prompt is in app/agent.py. The initial retrieval model is the team's SimSCE checkpoint pending benchmark results.

## Chunking

We chose a single configuration before measuring retrieval. A window takes as many complete words as fit within 112 tokens under all three passage tokenizers, including special tokens and E5's prefix. Adjacent windows share up to eight words. The overlap gives answers spanning a boundary some shared context. It also repeats text and can return adjacent passages with similar scores. Windows retain offsets into the original chapter so the interface can display the passage as written. The resulting 803 chunks have a median length of 56 words and 378 characters. The longest passage under each tokenizer used 112 tokens. See analysis/out/chunk_profile.json for the per-chapter counts.

## Reproduction

1. Copy .env.example to .env and select the directory containing the full U2T02 checkpoint. The verified local copy on this workstation is .cache/own-model.
2. Run python3 scripts/prepare_corpus.py for the release-pinned corpus. To prefetch the public encoders, run scripts/prepare_pretrained.py with the project's Python environment.
3. Start the stack with docker compose up --build -d. Open http://127.0.0.1:8000 for the dashboard.
4. Run scripts/ingest_corpus.py with a Python environment containing httpx. The script uploads all 16 chapters and waits for terminal status.
5. Run the judging, scoring and live comparison tools after reviewing the query set. See bench/protocol.md. Agent credentials belong in the local .env.
