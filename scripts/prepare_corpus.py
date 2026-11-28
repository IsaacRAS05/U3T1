"""Reproduce the English tutorial corpus from the PSF's versioned text release."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile

RELEASE = "python-3.13.9-docs-text"
URL = f"https://www.python.org/ftp/python/doc/3.13.9/{RELEASE}.zip"
DIGEST = "2522c3aee3c6617e99f7db5e43356471108739e35fe8a97b5d10da33832ff141"
ROOT = Path(__file__).resolve().parents[1]


def main():
    archive = ROOT / ".cache" / f"{RELEASE}.zip"
    archive.parent.mkdir(exist_ok=True)
    if not archive.exists():
        urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"Checksum mismatch for {archive}")
    corpus = ROOT / "corpus" / "python-tutorial"
    corpus.mkdir(parents=True, exist_ok=True)
    documents = []
    with ZipFile(archive) as source:
        for member in sorted(source.namelist()):
            path = Path(member)
            if path.parent.as_posix() != f"{RELEASE}/tutorial" or path.suffix != ".txt" or path.name == "index.txt":
                continue
            data = source.read(member)
            (corpus / path.name).write_bytes(data)
            documents.append(dict(filename=path.name, bytes=len(data),
                                  words=len(data.decode().split()), sha256=hashlib.sha256(data).hexdigest()))
        (corpus.parent / "PYTHON-LICENSE.txt").write_bytes(source.read(f"{RELEASE}/license.txt"))
    manifest = dict(source=URL, archive_sha256=DIGEST, language="English", documents=documents)
    (ROOT / "analysis/out").mkdir(parents=True, exist_ok=True)
    (ROOT / "analysis/out/corpus_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(len(documents), "chapters,", sum(d["words"] for d in documents), "words")


if __name__ == "__main__":
    main()
