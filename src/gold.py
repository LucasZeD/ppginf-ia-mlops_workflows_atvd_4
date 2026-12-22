"""Comparar cada modelo com a última observação anterior à referência."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

from src.bronze import CATEGORIES, publish
from src.analytics import INDICATORS, materialize, metric, ranking, read_db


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
    gold = materialize(database)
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
             f"Última consulta com até {limit} resultados por tarefa e ordenação (downloads, tendência e criação).",
             "A amostra diária conserva a última leitura de cada modelo visto no dia.",
             "Um modelo pode integrar mais de uma categoria.", "",
             f"Referência anterior mais recente no banco: {history}. Comparação com a data indicada por modelo."
             if history else "Primeira coleta. Usar como linha de base, sem comparação histórica.", "",
             "## Cobertura", "", "| Tarefa | Filtro | Modelos |", "|---|---|---:|"]
    for key, name in CATEGORIES.items():
        lines.append(f"| {name} | `{key}` | {len(groups[key])} |")
    with closing(read_db(gold)) as db:
        for indicator, title in INDICATORS.items():
            lines.extend(["", f"## {title}", ""])
            if indicator == "crescimento":
                lines.append("Diferença positiva do contador de downloads entre dois dias UTC consecutivos.")
            if indicator == "tendencias":
                lines.append("Pontuação trendingScore do Hub, independente da variação medida localmente.")
            lines.extend(["", "| Tarefa | Destaques da amostra |", "|---|---|"])
            for key, name in CATEGORIES.items():
                selected = ranking(db, day, key, indicator, min(limit, 3))
                labels = [f"[{r['model_id']}](https://huggingface.co/{quote(r['model_id'])}) "
                          f"({metric(r, indicator)})" for r in selected]
                lines.append(f"| {name} | {' · '.join(labels) or 'Sem registros comparáveis'} |")
    lines.extend(["", "## Observações completas por categoria"])
    for key, name in CATEGORIES.items():
        if groups[key]:
            lines.extend(["", f"### {name}", "",
                          "| Posição | Modelo | Downloads | Curtidas | Anterior | Observações |",
                          "|---:|---|---:|---:|---|---|"])
            lines.extend(f"| {i} | {line} |" for i, line in enumerate(groups[key], 1))
    lines.extend(["", "## Interpretação", "",
                  "A seleção é limitada e pode perder lançamentos entre consultas. Desempate por curtidas e identificador.",
                  "A alta do contador do Hub não corresponde necessariamente aos downloads ocorridos no dia.",
                  "Popularidade não mede qualidade, desempenho ou compatibilidade com hardware.",
                  "Perguntas sobre documentos não equivalem a OCR. n/d indica dado indisponível.",
                  "Criação indica a data do repositório, sem assegurar a primeira publicação pública.",
                  "Primeira observação indica entrada no histórico local. Revisão indica alteração do SHA, sem identificar o arquivo modificado.",
                  "Os sinais + e - expressam diferenças de contadores entre observações.", ""])
    path = gold.parent / f"{day}.md"
    publish(path, "\n".join(lines))
    print(f"{len(rows)} modelos processados em {path}")
    return path
