import json
import os
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Body, FastAPI, File, HTTPException, Path as ApiPath, Response

from storage import assemble_file, cid, save_file, save_object

app = FastAPI(title="Узел мини-IPFS")
ROOT = Path(os.getenv("DATA_DIR", "data"))
PEER = os.environ["IPFS_PEER"].rstrip("/")
Cid = Annotated[str, ApiPath(pattern="^[0-9a-f]{64}$")]


def local_object(kind, key):
    try:
        return (ROOT / kind / key).read_bytes()
    except FileNotFoundError:
        raise HTTPException(404, "Объект не найден")


def get_object(kind, key):
    """Сначала ищем у себя, при промахе берём у напарника и сохраняем."""
    path = ROOT / kind / key
    if path.is_file():
        return path.read_bytes()
    try:
        answer = httpx.get(f"{PEER}/{kind}/{key}", timeout=10, trust_env=False)
        if answer.status_code == 404:
            raise HTTPException(404, "Объекта нет на обеих нодах")
        answer.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(503, "Не удалось получить объект у напарника")
    if cid(answer.content) != key:
        raise HTTPException(502, "Хэш полученного объекта не совпал с CID")
    save_object(ROOT / kind, answer.content)
    return answer.content


@app.put("/files", summary="Загрузить файл и сохранить копию у напарника")
def upload(file: Annotated[bytes, File()]):
    key = save_file(ROOT, file)
    try:
        answer = httpx.put(f"{PEER}/replica", content=file,
                           headers={"Content-Type": "application/octet-stream"}, timeout=30, trust_env=False)
        answer.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(503, "Локальная копия сохранена. Повторите загрузку после запуска напарника")
    if answer.json()["cid"] != key:
        raise HTTPException(502, "Напарник вернул другой CID")
    return {"cid": key}


@app.put("/replica", summary="Принять копию файла от соседней ноды")
def receive_replica(data: Annotated[bytes, Body(media_type="application/octet-stream")] = b""):
    return {"cid": save_file(ROOT, data)}


@app.get("/files/{cid}", summary="Скачать собранный файл")
def download(cid: Cid):
    manifest = json.loads(get_object("manifests", cid))
    data = assemble_file(manifest, lambda key: get_object("blocks", key))
    return Response(data, media_type="application/octet-stream")


@app.get("/manifests/{cid}", summary="Получить локальный JSON-манифест")
def manifest(cid: Cid):
    return Response(local_object("manifests", cid), media_type="application/json")


@app.get("/blocks/{cid}", summary="Получить локальный блок")
def block(cid: Cid):
    return Response(local_object("blocks", cid), media_type="application/octet-stream")
