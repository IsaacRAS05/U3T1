"""Apply the additive PostgreSQL schema migration before the services start."""
from sqlalchemy import text

from app.database import Base, engine
from app.embedding.encoder import REGISTRY
from app import models  # noqa: F401 — registers document_jobs before migration
from app.storage import ensure_bucket


def migrate():
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(3030101)"))
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(bind=conn)
        conn.execute(text("""ALTER TABLE document_jobs
            ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE,
            ADD COLUMN IF NOT EXISTS stage VARCHAR NOT NULL DEFAULT 'QUEUED',
            ADD COLUMN IF NOT EXISTS lease UUID,
            ADD COLUMN IF NOT EXISTS heartbeat_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS priority VARCHAR NOT NULL DEFAULT 'normal',
            ADD COLUMN IF NOT EXISTS generation INTEGER NOT NULL DEFAULT 0,
            ADD COLUMN IF NOT EXISTS started_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS attempts INTEGER NOT NULL DEFAULT 0"""))

        conn.execute(text("""
            UPDATE document_jobs SET priority=metadata_info->>'priority'
            WHERE priority='normal' AND metadata_info->>'priority' IN ('high', 'low')
        """))
        conn.execute(text("""CREATE TABLE IF NOT EXISTS chunks(
            id BIGSERIAL PRIMARY KEY, document_id UUID NOT NULL REFERENCES document_jobs(id) ON DELETE CASCADE,
            chunk_uid TEXT NOT NULL, chunk_index INTEGER NOT NULL, char_start INTEGER NOT NULL,
            char_end INTEGER NOT NULL, text TEXT NOT NULL, UNIQUE(document_id, chunk_index))"""))
        for key, (_, _, dim) in REGISTRY.items():
            conn.execute(text(f"""CREATE TABLE IF NOT EXISTS embeddings_{key}(
                chunk_id BIGINT PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
                embedding vector({dim}) NOT NULL)"""))
            actual = conn.scalar(text("""
                SELECT format_type(atttypid, atttypmod)
                FROM pg_attribute
                WHERE attrelid = to_regclass(:table) AND attname = 'embedding'
                  AND NOT attisdropped
            """), {"table": f"embeddings_{key}"})
            if actual != f"vector({dim})":
                raise RuntimeError(f"embeddings_{key} requires vector({dim}), found {actual}")
        conn.execute(text("""UPDATE document_jobs SET status='QUEUED', stage='QUEUED',
            updated_at=now() - interval '1 day' WHERE status='COMPLETED' AND stage='QUEUED'"""))


def main():
    migrate()
    ensure_bucket()


if __name__ == "__main__":
    main()
