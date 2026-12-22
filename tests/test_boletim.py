"""Validar a seleção dos provedores e as duas versões do boletim."""

import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime

import httpx

from src import briefing
from src.analytics import materialize
from src.bronze import CATEGORIES, publish
from src.mcp_server import destaques
from src.newsletter import render
from src.silver import persist
from src.sizes import artifact, enrich, format_size


def test_seis_categorias_e_limite(tmp_path, monkeypatch):
    monkeypatch.setattr(briefing, "ROOT", tmp_path)
    day = datetime.now(UTC).date().isoformat()
    rows = {key: [{"id": f"lab/{key}-{i}", "downloads": i, "likes": 7 - i}
                  for i in range(7)] for key in CATEGORIES}
    source = tmp_path / "bronze/teste.json"
    publish(source, json.dumps({"reference_date": day, "responses": rows}))
    materialize(persist(source))
    result = destaques()
    assert result["dias_observados"] == 1 and len(result["categorias"]) == 6
    for group in result["categorias"].values():
        assert [r["downloads"] for r in group] == [6, 5, 4, 3, 2]
        assert group[0]["curtidas"] == 1 and group[0]["tamanho"] == "n/d"
        assert all("score" not in str(r) and r["url"].startswith("https://huggingface.co/") for r in group)
    briefing.weekly()
    assert (tmp_path / "gold" / f"semana-{day}.html").is_file()
    assert (tmp_path / "gold" / f"semana-{day}.txt").is_file()


def test_arquivo_sem_somar_variantes():
    files = [{"rfilename": "a.gguf", "size": 150}, {"rfilename": "b.gguf", "size": 246},
             {"rfilename": "model-00001-of-00004.safetensors", "size": 900},
             {"rfilename": "optimizer.pt", "size": 1600}, {"rfilename": "readme.md", "size": 260}]
    assert artifact(files) == (246, "b.gguf")
    assert format_size(2**30) == "1,00 GiB"
    assert format_size(2**29) == "512,00 MiB"


def test_revision_e_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(briefing, "ROOT", tmp_path)
    calls = []

    def fetch(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"sha": "a" * 40,
                                      "siblings": [{"rfilename": "a.bin", "size": 2**30}]})

    source = tmp_path / "bronze/teste.json"
    with httpx.Client(transport=httpx.MockTransport(fetch)) as client:
        for rev in ("a", "a", "b"):
            rows = {"text-generation": [{"id": "lab/model", "downloads": 10, "sha": rev * 40}]}
            publish(source, json.dumps({"reference_date": "2026-12-22", "responses": rows}))
            with closing(sqlite3.connect(materialize(persist(source)))) as db:
                db.row_factory = sqlite3.Row
                enrich(db, client)
            size = destaques()["categorias"]["llm"][0]["tamanho"]
            assert size == ("1,00 GiB" if rev == "a" else "n/d")
    assert len(calls) == 2


def test_sem_resultados_para_os_filtros():
    plain, html = render("2026-12-16", "2026-12-22", 1, [])
    for version in (plain, html):
        assert "Sem destaques para os filtros escolhidos" in version
        assert "1 de 7 dias" in version


def test_html_escapar_metadados():
    day = "2026-12-22"
    row = {"model_id": "lab/model", "likes": None, "downloads": 12500, "reference_date": day,
           "descricao": "tags <script>alert(1)</script>", "weight_bytes": 2**30}
    plain, html = render(day, day, 1, [("Imagens", "tendencias", [row])])
    assert "<script>" not in html and "&lt;script&gt;" in html
    for value in ("12.500", "1,00 GiB ST", "https://huggingface.co/lab/model", "n/d"):
        assert value in plain and value in html
    assert "score" not in plain + html
