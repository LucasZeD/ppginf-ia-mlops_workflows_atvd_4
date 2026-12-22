"""Complementar as medidas ausentes usando apenas o inventário da revisão observada."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

import httpx

from src.analytics import ranking
from src.bronze import API, CATEGORIES


def artifact(files):
    # Selecionar um arquivo concreto e evitar somar variantes ou contar uma parte como modelo.
    extensions = (".safetensors", ".gguf", ".bin", ".pt", ".pth", ".onnx", ".ckpt", ".tflite")
    candidates = []
    for item in files:
        name, size = item.get("rfilename", ""), item.get("size")
        if not name.lower().endswith(extensions) or type(size) is not int or size <= 0:
            continue
        if re.search(r"-\d+-of-\d+\.|(?:^|/)(?:optimizer|training_args|scheduler)\.", name):
            continue
        candidates.append((size, name))
    return max(candidates, default=None)


def measure(row):
    # Distinguir o total de SafeTensors de um único arquivo representativo.
    if row["weight_bytes"]:
        return row["weight_bytes"], "SafeTensors"
    if row.get("size_bytes"):
        return row["size_bytes"], row["filename"]
    return None, "indisponível"


def format_size(size):
    if not size:
        return "n/d"
    if size < 2**20:
        return f"{size} B"
    unit, divisor = ("GiB", 2**30) if size >= 2**30 else ("MiB", 2**20)
    return f"{size / divisor:.2f} {unit}".replace(".", ",")


def link(row):
    return "https://huggingface.co/" + quote(row["model_id"], safe="/")


def enrich(db, client):
    end = db.execute("SELECT max(reference_date) FROM indicadores").fetchone()[0]
    if not end:
        raise ValueError("Executar a coleta antes de complementar os tamanhos.")
    for category in CATEGORIES:
        for row in ranking(db, end, category, "popularidade", 5, 7):
            model, revision = row["model_id"], row["revision"]
            if measure(row)[0] or not re.fullmatch(r"[0-9a-f]{40}", revision or ""):
                continue
            # Consultar somente metadados da revisão exata e tolerar indisponibilidade do Hub.
            try:
                result = client.get(f"{API}/{quote(model)}/revision/{revision}", params={"blobs": "true"})
                result.raise_for_status()
                payload = result.json()
                if payload.get("sha") != revision:
                    continue
                selected = artifact(payload.get("siblings", []))
            except (httpx.HTTPError, ValueError) as error:
                print(model, type(error).__name__)
                continue
            if selected:
                size, name = selected
                with db:
                    db.execute("INSERT OR IGNORE INTO arquivos VALUES (?,?,?,?)",
                               (model, revision, name, size))
                print(model, name, size)
            else:
                print(model, "sem arquivo individual identificado")


if __name__ == "__main__":
    from src.analytics import materialize

    gold = materialize(Path("dados/silver/radar.sqlite"))
    with closing(sqlite3.connect(gold)) as db, httpx.Client(timeout=15) as client:
        db.row_factory = sqlite3.Row
        enrich(db, client)
