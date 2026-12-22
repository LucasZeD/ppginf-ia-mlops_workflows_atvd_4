"""Consolidar por identificador e manter uma observação por modelo e dia."""

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS models (
    model_id TEXT PRIMARY KEY,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    metadata TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS model_snapshots (
    model_id TEXT REFERENCES models(model_id),
    reference_date TEXT NOT NULL,
    downloads INTEGER,
    likes INTEGER,
    metadata TEXT NOT NULL,
    PRIMARY KEY (model_id, reference_date)
);
CREATE INDEX IF NOT EXISTS snapshot_day ON model_snapshots(reference_date);
"""


def timestamp(value):
    # Converter datas válidas para UTC para comparar dias sem ambiguidade de fuso.
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo:
                return parsed.astimezone(UTC).isoformat()
        except ValueError:
            pass
    return None


def counter(value):
    # Preservar a distinção entre um contador ausente e um zero observado.
    return value if type(value) is int and value >= 0 else None


def normalize(responses):
    models = {}
    for category, rows in responses.items():
        for row in rows:
            identifier = row["id"].strip()
            if not identifier:
                raise ValueError("Identificador vazio")
            if identifier in models:
                # Manter a primeira leitura e reunir todas as categorias do lote.
                categories = models[identifier]["categories"]
                if category not in categories:
                    categories.append(category)
                continue
            tags = row.get("tags")
            tags = sorted({t for t in tags if isinstance(t, str)}) if isinstance(tags, list) else []
            weights = row.get("safetensors")
            if not isinstance(weights, dict):
                weights = {}
            models[identifier] = {
                "trendingScore": counter(row.get("trendingScore")),
                "parameters": counter(weights.get("total")),
                "weight_bytes": counter(weights.get("totalFileSize")),
                "categories": [category], "tags": tags,
                "license": [t[8:] for t in tags if t.startswith("license:")],
                "formats": [t for t in tags if t in ("gguf", "safetensors", "onnx")],
                "pipeline_tag": row.get("pipeline_tag"), "sha": row.get("sha"),
                "createdAt": timestamp(row.get("createdAt")),
                "lastModified": timestamp(row.get("lastModified")),
                "downloads": counter(row.get("downloads")), "likes": counter(row.get("likes")),
            }
    return models


def silver_path(root: Path) -> Path:
    # Migrar apenas com o gravador antigo parado e sem sobrescrever outro catálogo.
    legacy = root / "radar.sqlite"
    target = root / "silver" / "radar.sqlite"
    target.parent.mkdir(parents=True, exist_ok=True)
    if legacy.exists():
        if target.exists() or any(root.glob("radar.sqlite-*")):
            raise RuntimeError("Conferir a existência de dois bancos ou de uma transação antiga.")
        with closing(sqlite3.connect(legacy)) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Falha de integridade no banco anterior.")
            db.execute("SELECT model_id FROM model_snapshots LIMIT 1")
        legacy.rename(target)
    return target


def persist(path: Path) -> Path:
    batch = json.loads(path.read_text(encoding="utf-8"))
    day = batch["reference_date"]
    # Aceitar os JSONs anteriores e combinar os recortes antes de deduplicar.
    samples = batch["samples"] if "samples" in batch else {"downloads": batch["responses"]}
    combined = {}
    for sample in samples.values():
        for category, rows in sample.items():
            combined.setdefault(category, []).extend(rows)
    models = normalize(combined)
    database = silver_path(path.parents[1])
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        # Atualizar as duas tabelas na mesma transação e impedir regressão do estado atual.
        for identifier, model in models.items():
            metadata = json.dumps(model, ensure_ascii=False)
            db.execute("""
                INSERT INTO models VALUES (?, ?, ?, ?)
                ON CONFLICT(model_id) DO UPDATE SET
                  first_seen = min(first_seen, excluded.first_seen),
                  last_seen = max(last_seen, excluded.last_seen),
                  metadata = CASE WHEN excluded.last_seen >= last_seen
                                  THEN excluded.metadata ELSE metadata END
            """, (identifier, day, day, metadata))
            db.execute("""
                INSERT INTO model_snapshots VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(model_id, reference_date) DO UPDATE SET
                  downloads = excluded.downloads, likes = excluded.likes,
                  metadata = excluded.metadata
            """, (identifier, day, model["downloads"], model["likes"], metadata))
    print(f"{len(models)} modelos distintos validados e gravados em {database}")
    return database
