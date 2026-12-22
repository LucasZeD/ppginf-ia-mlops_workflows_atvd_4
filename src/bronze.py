"""Consultar as tarefas do Hub e publicar o lote completo de uma só vez."""

import json
from pathlib import Path

import httpx

API = "https://huggingface.co/api/models"
CATEGORIES = {
    "text-generation": "Geração de texto",
    "automatic-speech-recognition": "Reconhecimento de fala",
    "text-to-speech": "Síntese de voz",
    "document-question-answering": "Perguntas sobre documentos",
    "text-to-image": "Geração de imagens",
    "text-to-video": "Geração de vídeos",
}
FIELDS = ["createdAt", "lastModified", "downloads", "likes", "tags", "pipeline_tag", "sha"]


def publish(path: Path, content: str):
    # Gravar no mesmo diretório para trocar o arquivo sem expor conteúdo parcial.
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def collect(root: Path, day: str, limit: int) -> Path:
    if not 1 <= limit <= 100:
        raise ValueError("Escolher de 1 a 100 modelos por tarefa.")

    batches = {}
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for category in CATEGORIES:
            # Solicitar apenas metadados e restringir o volume antes da transferência.
            response = client.get(API, params={
                "pipeline_tag": category, "sort": "downloads", "direction": -1,
                "limit": limit, "expand": FIELDS,
            })
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list) or not 0 < len(rows) <= limit:
                raise ValueError(f"Volume inesperado para {category}")
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
                    raise ValueError(f"Modelo sem identificador em {category}")
            batches[category] = rows
            print(f"{category} | {len(rows)} registros coletados")

    # Preservar a coleta anterior se uma das seis consultas falhar.
    path = root / "bronze" / f"{day}.json"
    batch = {"reference_date": day, "limit": limit, "responses": batches}
    publish(path, json.dumps(batch, ensure_ascii=False, indent=2))
    return path
