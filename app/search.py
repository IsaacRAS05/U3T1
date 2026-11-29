"""Exact cosine retrieval shared by the API, benchmark and agent."""
from time import perf_counter

from app.embedding.encoder import REGISTRY, encode_queries


def search(db, query, model="own", k=5, *, timings=None):
    if model not in REGISTRY or not query.strip() or not 1 <= k <= 100:
        raise ValueError("Expected a supported model, nonempty query and k from 1 to 100")
    from sqlalchemy import text

    start = perf_counter()
    vector = encode_queries(model, [query])[0].tolist()
    embedded = perf_counter()
    rows = db.execute(text(search_sql(model)), {"q": str(vector), "k": k}).mappings().all()
    if timings is not None:
        timings.update(embedding_ms=(embedded - start) * 1000, sql_ms=(perf_counter() - embedded) * 1000)
    return rows


def search_sql(model, active_only=True):
    if model not in REGISTRY:
        raise ValueError("Unsupported model")
    where = "WHERE d.is_active AND d.status='COMPLETED'" if active_only else ""
    return f"""
        SELECT c.id AS chunk_id, c.chunk_uid, c.document_id, d.filename, c.chunk_index,
               c.char_start, c.char_end, c.text,
               1 - (e.embedding <=> CAST(:q AS vector)) AS score
        FROM embeddings_{model} e JOIN chunks c ON c.id=e.chunk_id
        JOIN document_jobs d ON d.id=c.document_id
        {where}
        ORDER BY e.embedding <=> CAST(:q AS vector), c.chunk_uid, c.id LIMIT :k
    """
