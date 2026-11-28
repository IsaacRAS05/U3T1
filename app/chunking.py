"""Word-aligned windows with stable offsets and one fixed 112-token content budget."""
import hashlib
import re

from app.embedding.encoder import REGISTRY, count_tokens


def chunks(text, document_hash):
    words = list(re.finditer(r"\S+", text))
    start = 0
    index = 0
    while start < len(words):
        lo, hi = start + 1, min(start + 112, len(words))
        first = words[start].start()
        while lo <= hi:
            mid = (lo + hi) // 2
            piece = text[first:words[mid - 1].end()]
            if all(count_tokens(key, piece) <= 112 for key in REGISTRY):
                lo = mid + 1
            else:
                hi = mid - 1
        if hi == start:
            # A single long token sequence may still split under a subword tokenizer.
            word_end = words[start].end()
            while first < word_end:
                end = min(first + 24, word_end)
                while end > first and any(count_tokens(k, text[first:end]) > 112 for k in REGISTRY):
                    end -= 1
                if first == end:
                    raise ValueError("A single character exceeds the tokenizer budget")
                yield _chunk(text, document_hash, index, first, end)
                first, index = end, index + 1
            start += 1
        else:
            yield _chunk(text, document_hash, index, first, words[hi - 1].end())
            index += 1
            if hi == len(words):
                break
            start = max(start + 1, hi - 8)


def _chunk(text, document_hash, index, first, end):
    uid = hashlib.sha256(f"{document_hash}:{first}:{end}".encode()).hexdigest()
    return dict(chunk_uid=uid, chunk_index=index, char_start=first, char_end=end, text=text[first:end])
