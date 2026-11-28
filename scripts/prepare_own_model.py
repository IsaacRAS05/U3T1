"""Materialize the pinned team checkpoint in the local cache for a fresh clone."""
import hashlib
import shutil
from pathlib import Path
from urllib.request import urlopen
from scripts.verify_own_model import DIGEST, FILES

ROOT = Path(__file__).resolve().parents[1]
REVISION = "28285c2e67967644d8482b8b0dc95b1da23dc8fa"
BASE = f"https://huggingface.co/Elpapudex/SimSCE_supervised_full/resolve/{REVISION}"


def main():
    folder = ROOT / ".cache/own-model"
    for name in FILES:
        target = folder / name
        if target.exists():
            if name != "model.safetensors":
                continue
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == DIGEST:
                    continue
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(target.suffix+".part")
        with urlopen(f"{BASE}/{name}", timeout=120) as stream, temp.open("wb") as out:
            shutil.copyfileobj(stream, out)
        if name == "model.safetensors":
            with temp.open("rb") as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest() != DIGEST:
                    raise ValueError("Downloaded team checkpoint failed its checksum")
        temp.replace(target)
    print(folder)


if __name__=="__main__":
    main()
