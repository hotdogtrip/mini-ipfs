"""Как файл превращается в блоки и обратно. Здесь нет HTTP и Docker."""

import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

CHUNK_SIZE = 64 * 1024  # 64 КиБ


def split_chunks(data, size=CHUNK_SIZE):
    return [data[i:i + size] for i in range(0, len(data), size)]


def cid(data):
    return hashlib.sha256(data).hexdigest()


def save_object(folder, data):
    key = cid(data)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / key
    if not target.exists():
        # При двух одновременных запросах читатель увидит только готовый файл.
        with NamedTemporaryFile(dir=folder, delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(target)
    return key


def save_file(root, data):
    keys = [save_object(root / "blocks", block) for block in split_chunks(data)]
    manifest = json.dumps({"chunks": keys}, separators=(",", ":")).encode()
    return save_object(root / "manifests", manifest)


def assemble_file(manifest, read_block):
    return b"".join(read_block(key) for key in manifest["chunks"])
