"""Comparar cada modelo com a última observação anterior à referência."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

from src.bronze import CATEGORIES, publish


def changes(current, previous, day, history):
    labels = []
    if (current["createdAt"] or "")[:10] == day:
        labels.append("criado na data")
    if not history:
        labels.append("linha de base")
    elif previous is None:
        labels.append("primeira observação")
    else:
        # Distinguir mudança de revisão de oscilações nos contadores de popularidade.
        for field, label in [("sha", "revisão"), ("lastModified", "modificação"),
                             ("tags", "tags"), ("pipeline_tag", "tarefa"),
                             ("downloads", "downloads"), ("likes", "curtidas")]:
            old, new = previous[field], current[field]
            if old != new:
                if old is None or new is None:
                    labels.append(f"{label} (disponibilidade)")
                elif field in ("downloads", "likes"):
                    labels.append(f"{label} {new - old:+d}")
                else:
                    labels.append(label)
    return ", ".join(labels) or "sem alteração"


def report(database: Path, day: str, limit: int) -> Path:
    with closing(sqlite3.connect(database)) as db:
        history = db.execute("SELECT max(reference_date) FROM model_snapshots WHERE reference_date < ?",
                             (day,)).fetchone()[0]
        # Buscar o último registro de cada modelo mesmo se ele tiver saído da amostra.
        rows = db.execute("""
            SELECT s.model_id, s.metadata, p.metadata, p.reference_date
            FROM model_snapshots s LEFT JOIN model_snapshots p
              ON p.model_id = s.model_id AND p.reference_date = (
                  SELECT max(reference_date) FROM model_snapshots
                  WHERE model_id = s.model_id AND reference_date < s.reference_date
              )
            WHERE s.reference_date = ?
            ORDER BY s.downloads DESC, s.likes DESC, s.model_id
        """, (day,)).fetchall()

    groups = {key: [] for key in CATEGORIES}
    for identifier, raw, prior, date in rows:
        model = json.loads(raw)
        status = changes(model, json.loads(prior) if prior else None, day, history)
        link = f"[{identifier}](https://huggingface.co/{quote(identifier)})"
        values = [str(model[k]) if model[k] is not None else "n/d" for k in ("downloads", "likes")]
        for key in model["categories"]:
            groups[key].append(" | ".join([link, *values, date or "n/d", status]))

    lines = [f"# ModelRadar | {day} (UTC)", "",
             f"**{len(rows)} modelos distintos** na amostra diária do [Hugging Face](https://huggingface.co/models).",
             f"Última consulta com até {limit} modelos por filtro `pipeline_tag`, em ordem decrescente de downloads.",
             "Consolidar todas as observações do dia, mantendo a última leitura de cada modelo.",
             "Um modelo pode integrar mais de uma categoria.", "",
             f"Referência anterior mais recente no banco: {history}. Comparação com a data indicada por modelo."
             if history else "Primeira coleta. Usar como linha de base, sem comparação histórica.", "",
             "## Cobertura", "", "| Tarefa | Filtro | Modelos |", "|---|---|---:|"]
    for key, name in CATEGORIES.items():
        lines.append(f"| {name} | `{key}` | {len(groups[key])} |")
    for key, name in CATEGORIES.items():
        if groups[key]:
            lines.extend(["", f"## {name}", "",
                          "| Posição | Modelo | Downloads | Curtidas | Anterior | Observações |",
                          "|---:|---|---:|---:|---|---|"])
            lines.extend(f"| {i} | {line} |" for i, line in enumerate(groups[key], 1))
    lines.extend(["", "## Interpretação", "",
                  "A amostra limitada por downloads não representa todo o catálogo. Desempate por curtidas e identificador.",
                  "Popularidade não mede qualidade, desempenho ou compatibilidade com hardware.",
                  "Perguntas sobre documentos não equivalem a OCR. n/d indica dado indisponível.",
                  "Criação indica a data do repositório, sem assegurar a primeira publicação pública.",
                  "Primeira observação indica entrada no histórico local. Revisão indica alteração do SHA, sem identificar o arquivo modificado.",
                  "Os sinais + e - expressam diferenças de contadores entre observações.", ""])
    path = database.parent / "gold" / f"{day}.md"
    publish(path, "\n".join(lines))
    print(f"{len(rows)} modelos processados em {path}")
    return path
