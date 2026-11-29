# Database storage

Active indexed documents 16. Total vectors 2409.

| Table | rows | heap_bytes | index_bytes | auxiliary_bytes | total_bytes | mean_column_bytes | vector_payload_bytes | computed_halfvec_payload_bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| document_jobs | 16 | 24576 | 49152 | 204800 | 278528 | — | — | — |
| chunks | 803 | 1703936 | 319488 | 32768 | 2056192 | — | — | — |
| embeddings_own | 803 | 196608 | 40960 | 13344768 | 13582336 | 3076.0 | 3080 | 1544 |
| embeddings_sym | 803 | 5251072 | 40960 | 32768 | 5324800 | 1544.0 | 1544 | 776 |
| embeddings_e5 | 803 | 196608 | 40960 | 13344768 | 13582336 | 3076.0 | 3080 | 1544 |
