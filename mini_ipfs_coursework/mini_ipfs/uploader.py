import os
import random

import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Генератор картинок")
NODE = os.environ["IPFS_NODE"].rstrip("/")


@app.post("/generate", summary="Создать цветной квадрат SVG и загрузить его на первую ноду")
def generate():
    color = random.choice(["tomato", "gold", "seagreen", "skyblue", "orchid"])
    image = (f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
             f'<rect width="100" height="100" fill="{color}"/></svg>')
    try:
        answer = httpx.put(f"{NODE}/files",
                           files={"file": ("square.svg", image.encode(), "image/svg+xml")},
                           timeout=40, trust_env=False)
        answer.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(503, "Не удалось загрузить картинку на ноду")
    return {"filename": "square.svg", "color": color, "cid": answer.json()["cid"]}
