"""Запуск на компьютере пользователя: python integration.py"""

import json
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen

NODE1 = "http://127.0.0.1:8001"
NODE2 = "http://127.0.0.1:8002"


def compose(*args):
    subprocess.run(["docker", "compose", *args], cwd=Path(__file__).parent, check=True)


def wait_ready(url):
    for _ in range(60):
        try:
            with urlopen(url + "/openapi.json", timeout=1):
                return
        except (URLError, TimeoutError, ConnectionError):
            time.sleep(1)
    raise RuntimeError(f"Сервис не запустился: {url}")


def upload(path):
    reply = subprocess.check_output([
        "curl", "--silent", "--show-error", "--fail", "--max-time", "45",
        "-X", "PUT", "-F", f"file=@{path.name}", NODE1 + "/files",
    ], cwd=path.parent)
    return json.loads(reply)["cid"]


def main():
    compose("up", "-d", "--build")
    wait_ready(NODE1)
    wait_ready(NODE2)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "original.bin"
        original = os.urandom(150_000)  # Три чанка, новый CID для каждого запуска.
        path.write_bytes(original)
        key = upload(path)
        print("Файл загружен на первую ноду. CID:", key)
        compose("stop", "node1")
        try:
            with urlopen(f"{NODE2}/files/{key}", timeout=15) as response:
                restored = response.read()
            if restored != original:
                raise RuntimeError("Скачанный файл отличается от оригинала")
            print("Проверка пройдена. Вторая нода вернула все 150 000 байт.")
        finally:
            compose("start", "node1")
            wait_ready(NODE1)


if __name__ == "__main__":
    main()
