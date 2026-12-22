"""Conferir as tabelas Markdown dos clientes contra a mesma coleta disponível no MCP."""

import sys
from pathlib import Path

from src.mcp_server import destaques


def check(path, groups):
    observed = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            category = line[3:].lower().strip().replace("í", "i")
            observed[category] = []
        elif line.startswith("| ["):
            model, downloads, likes, size, detail = (v.strip() for v in line.strip("|").split("|"))
            if not detail:
                raise ValueError(f"Falta o diferencial de {model}.")
            observed[category].append((model, downloads, likes, size))
    if list(observed) != list(groups):
        raise ValueError("Categorias ou ordem divergentes.")
    for key, rows in groups.items():
        expected = []
        for row in rows:
            url = row["url"]
            model = url.removeprefix("https://huggingface.co/")
            size = row["tamanho"]
            if size != "n/d":
                size += " ST" if row["origem"] == "SafeTensors" else " ARQ"
            expected.append((f"[{model}]({url})", str(row["downloads"]), str(row["curtidas"]), size))
        if len(rows) != 5 or observed[key] != expected:
            raise ValueError(f"Conferir os cinco registros de {key} em {path}.")
    print(f"{path.name} | {len(groups)} categorias | 30 de 30 linhas conferidas")


if __name__ == "__main__":
    result = destaques()
    print("Referência UTC", result["ate_utc"], "| Dias observados", result["dias_observados"])
    for file in sys.argv[1:] or ["docs/testes/claude.md", "docs/testes/codex.md"]:
        check(Path(file), result["categorias"])
