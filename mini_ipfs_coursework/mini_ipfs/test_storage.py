import json

from storage import CHUNK_SIZE, assemble_file, cid, save_file, split_chunks


def test_chunks():
    assert split_chunks(b"abcdefg", 3) == [b"abc", b"def", b"g"]
    assert split_chunks(b"abcdef", 3) == [b"abc", b"def"]
    assert split_chunks(b"") == []


def test_cid():
    assert cid(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_assembly(tmp_path):
    data = b"B" * CHUNK_SIZE + b"A" * CHUNK_SIZE + b"B" * CHUNK_SIZE + b"!"
    key = save_file(tmp_path, data)
    raw = (tmp_path / "manifests" / key).read_bytes()
    assert cid(raw) == key
    manifest = json.loads(raw)
    assert len(manifest["chunks"]) == 4
    assert len(list((tmp_path / "blocks").iterdir())) == 3
    assert assemble_file(manifest, lambda k: (tmp_path / "blocks" / k).read_bytes()) == data


def test_empty_file(tmp_path):
    key = save_file(tmp_path, b"")
    manifest = json.loads((tmp_path / "manifests" / key).read_bytes())
    assert manifest == {"chunks": []}
    assert assemble_file(manifest, lambda k: (tmp_path / "blocks" / k).read_bytes()) == b""
