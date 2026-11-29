"""Verify live schema dimensions, data lifecycle, or the active tutorial index in Compose."""
import hashlib
import json
import time
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from minio.error import S3Error
from sqlalchemy import text

from app import db_init
from app.database import engine
from app.storage import BUCKET_NAME, minio_client


def one(conn, sql, **params):
    return conn.scalar(text(sql), params)


def manifest_check():
    chapters = json.loads(Path('/app/analysis/out/corpus_manifest.json').read_text())['documents']
    expected = {'python-3.13.9-' + r['filename']: r['sha256'] for r in chapters}
    with engine.connect() as conn:
        rows = conn.execute(text('''SELECT d.filename, d.status, d.extracted_text,
           count(c.id) chunks, count(DISTINCT c.chunk_uid) unique_chunks,
           count(o.chunk_id) own, count(s.chunk_id) sym, count(e.chunk_id) e5
           FROM document_jobs d LEFT JOIN chunks c ON c.document_id=d.id
           LEFT JOIN embeddings_own o ON o.chunk_id=c.id
           LEFT JOIN embeddings_sym s ON s.chunk_id=c.id
           LEFT JOIN embeddings_e5 e ON e.chunk_id=c.id
           WHERE d.is_active GROUP BY d.id ORDER BY d.filename''')).mappings().all()
    assert len(rows) == len(expected) == 16 and {r['filename'] for r in rows} == expected.keys()
    report = []
    for row in rows:
        r = dict(row)
        r['sha256'] = hashlib.sha256(r.pop('extracted_text').encode()).hexdigest()
        assert r['status'] == 'COMPLETED' and r['sha256'] == expected[r['filename']], r
        assert 0 < r['chunks'] == r['unique_chunks'] == r['own'] == r['sym'] == r['e5'], r
        report.append(r)
    print(json.dumps({'status': 'PASS', 'active_documents': len(rows), 'chapters': report}, indent=2))


def dimension_check():
    for key, entry in list(db_init.REGISTRY.items()):
        db_init.REGISTRY[key] = (*entry[:2], 1)
        try:
            try:
                db_init.migrate()
            except RuntimeError as exc:
                assert str(exc) == f'embeddings_{key} requires vector(1), found vector({entry[2]})', exc
                print(str(exc) + ' (migration rejected; transaction rolled back)')
            else:
                raise AssertionError(f'Migration accepted mismatched dimension for {key}')
        finally:
            db_init.REGISTRY[key] = entry


def signature(job):
    with engine.connect() as conn:
        state = {'chunks': [tuple(r) for r in conn.execute(text('''SELECT id, xmin::text, ctid::text
            FROM chunks WHERE document_id=:job ORDER BY id'''), {'job': job})]}
        for key in db_init.REGISTRY:
            state[key] = [tuple(r) for r in conn.execute(text(f'''SELECT e.chunk_id, e.xmin::text, e.ctid::text
                FROM embeddings_{key} e JOIN chunks c ON c.id=e.chunk_id
                WHERE c.document_id=:job ORDER BY e.chunk_id'''), {'job': job})]
    return state


def lifecycle_check():
    with httpx.Client(base_url='http://api:8000/api/v1', timeout=60, trust_env=False) as client:
        def call(method, path, **kwargs):
            r = client.request(method, path, **kwargs)
            r.raise_for_status()
            return r

        marker = f'test-{uuid4()}'
        name = f'{marker}.txt'
        payload = f'{marker}. The rare-bird observatory closes at eleven on Tuesdays.'.encode()
        r = call('POST', '/documents/upload', files={'file': (name, payload, 'text/plain')})
        job = UUID(r.json()['job_id'])
        path = f'/documents/{job}'
        assert r.status_code == 202
        stages = []
        try:
            expires = time.monotonic() + 120
            while time.monotonic() < expires:
                state = call('GET', path + '/status').json()
                if state['stage'] not in stages:
                    stages.append(state['stage'])
                assert state['status'] != 'FAILED', state
                if state['status'] == 'COMPLETED':
                    break
                time.sleep(0.1)
            else:
                raise TimeoutError(job)
            row = call('GET', '/documents', params={'q': name}).json()
            assert any(j['job_id'] == str(job) for j in row['jobs'])
            with engine.connect() as conn:
                key = one(conn, 'SELECT file_key FROM document_jobs WHERE id=:job', job=job)
            assert minio_client.stat_object(BUCKET_NAME, key).size == len(payload)
            before = signature(job)
            ids = [r[0] for r in before['chunks']]
            assert ids and all([r[0] for r in before[k]] == ids for k in db_init.REGISTRY)
            call('POST', path + '/deactivate')
            assert not call('GET', path + '/status').json()['searchable']
            call('POST', path + '/activate')
            after = signature(job)
            same = call('GET', path + '/status').json()
            assert before == after and same['attempts'] == state['attempts'] and same['started_at'] == state['started_at']
        finally:
            assert call('DELETE', path).status_code == 204
        assert client.get(path + '/status').status_code == 404
        deleted = signature(job)
        with engine.connect() as conn:
            assert all(one(conn, f'SELECT count(*) FROM embeddings_{k} WHERE chunk_id=ANY(:ids)', ids=ids) == 0 for k in db_init.REGISTRY)
        assert not any(deleted.values())
        try:
            minio_client.stat_object(BUCKET_NAME, key)
        except S3Error as exc:
            assert exc.code == 'NoSuchKey', exc
            object_state = exc.code
        else:
            raise AssertionError('Raw object still exists')
        models = call('GET', '/models').json()
        print(json.dumps({'status': 'PASS', 'upload_http': 202, 'job': str(job), 'stages': stages,
                          'final_state': state, 'before': before, 'after_activation': after,
                          'after_deletion': deleted, 'raw_object_after_delete': object_state,
                          'models': models}, indent=2))


if __name__ == '__main__':
    import sys
    {'manifest': manifest_check, 'dimension': dimension_check, 'lifecycle': lifecycle_check}[sys.argv[1]]()
