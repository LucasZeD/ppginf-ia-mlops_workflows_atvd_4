"""Reproduzir as consultas e entregas em bancos e canais isolados."""

import asyncio
import json
import sys
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src import briefing, telegram
from src.analytics import describe, materialize, memory, ranking, read_db
from src.bronze import publish
from src.mcp_server import consultar, enviar_boletim, estimar_vram
from src.silver import persist, silver_path

IMAGE = "text-to-image"


def batch(root, day, n):
    # Sobrepor registros dos três filtros para validar a chave de deduplicação.
    rows = [{"id": "lab/base", "downloads": 1000 + n, "trendingScore": 2},
            {"id": "lab/novo", "downloads": 10 + n * 20, "trendingScore": 42,
             "createdAt": day + "T12:00:00Z", "safetensors": {"total": 2**30, "totalFileSize": 2**31}}]
    samples = {"downloads": {IMAGE: rows, "automatic-speech-recognition": [{"id": "lab/voz", "downloads": 7}]},
               "trendingScore": {IMAGE: [rows[1]]},
               "createdAt": {IMAGE: [{"id": "lab/zero", "downloads": n}]}}
    path = root / "bronze" / f"{day}.json"
    publish(path, json.dumps({"reference_date": day, "samples": samples}))
    return persist(path)


@pytest.fixture
def data(tmp_path, monkeypatch):
    root = tmp_path / "dados"
    monkeypatch.setattr(briefing, "ROOT", root)
    today = datetime.now(UTC).date()
    batch(root, (today - timedelta(days=1)).isoformat(), 0)
    silver = batch(root, today.isoformat(), 1)
    materialize(silver)
    return root, today


def test_migrar_sem_sobrescrever(tmp_path):
    target = batch(tmp_path, "2026-03-01", 1)
    old = tmp_path / "radar.sqlite"
    target.rename(old)
    initial = old.read_bytes()
    assert silver_path(tmp_path) == target
    assert not old.exists() and target.read_bytes() == initial
    old.write_bytes(initial)
    with pytest.raises(RuntimeError):
        silver_path(tmp_path)


def test_gold_e_crescimento(data):
    root, today = data
    gold = materialize(root / "silver/radar.sqlite")
    with closing(read_db(gold)) as db:
        assert db.execute("SELECT count(*) FROM indicadores").fetchone()[0] == 8
        assert db.execute("SELECT count(*) FROM lancamentos").fetchone()[0] == 2
        rows = ranking(db, today.isoformat(), IMAGE, "crescimento")
        assert rows[0]["model_id"] == "lab/novo"
        assert rows[0]["delta"] == 20 and rows[0]["growth_pct"] == 200
        assert next(r for r in rows if r["model_id"] == "lab/zero")["growth_pct"] is None
        assert not ranking(db, (today - timedelta(days=1)).isoformat(), IMAGE, "crescimento")
        assert "0.50 GiB" in memory(rows[0], 4)
    assert "2.00 GiB" in estimar_vram("lab/novo")
    assert "Sem metadados" in estimar_vram("lab/base")
    assert consultar("imagem", "tendencias")["modelos"][0]["model_id"] == "lab/novo"
    assert consultar("imagem", "popularidade")["modelos"][0]["model_id"] == "lab/base"


def test_lacuna_e_data_retroativa(tmp_path):
    batch(tmp_path, "2026-02-02", 0)
    gold = materialize(batch(tmp_path, "2026-02-04", 2))
    with closing(read_db(gold)) as db:
        assert not ranking(db, "2026-02-04", IMAGE, "crescimento")
    materialize(batch(tmp_path, "2026-02-03", 1))
    with closing(read_db(gold)) as db:
        assert ranking(db, "2026-02-04", IMAGE, "crescimento")[0]["delta"] == 20


def test_preferencias_e_janela(data):
    _, today = data
    assert "RECONHECIMENTO DE FALA" in briefing.digest()
    telegram.respond("Quero parar de ver tendências em STT e focar em modelos de imagem")
    telegram.respond("/indicadores crescimento")
    body = briefing.digest()
    assert "RECONHECIMENTO DE FALA" not in body and "lab/novo" in body
    assert "Tendências do Hub" not in body
    assert "2 de 7 dias" in body and "Alta diária de +20" in body
    assert "score" not in body and "42 contra 2" not in body
    with pytest.raises(ValueError):
        briefing.preferences(categorias=["inexistente"])
    assert briefing.preferences()["categorias"] == ["imagem"]
    with pytest.raises(ValueError):
        briefing.digest(today + timedelta(days=7))


def test_email_sem_envio_real(data, monkeypatch):
    smtp = MagicMock()
    monkeypatch.setattr(briefing.smtplib, "SMTP_SSL", smtp)
    monkeypatch.setenv("RADAR_EMAIL", "0")
    assert "desativado" in enviar_boletim(True)
    monkeypatch.setenv("RADAR_EMAIL", "1")
    for key in ("SMTP_HOST", "SMTP_USER", "RADAR_TO", "SMTP_PASSWORD"):
        monkeypatch.setenv(key, "local@example.invalid")
    assert "confirmação" in enviar_boletim()
    smtp.assert_not_called()
    assert "Boletim enviado" in enviar_boletim(True)
    assert "já enviado" in enviar_boletim(True)
    sent = smtp.return_value.__enter__.return_value.send_message
    sent.assert_called_once()
    msg = sent.call_args.args[0]
    assert msg.get_content_type() == "multipart/alternative"
    assert "lab/novo" in msg.get_body(("plain",)).get_content()
    assert "https://huggingface.co/lab/novo" in msg.get_body(("html",)).get_content()


def test_telegram_e_contexto_local(data, monkeypatch):
    msg = {"chat": {"type": "private", "id": 12}, "from": {"id": 12}}
    assert telegram.authorized(msg, 12) and not telegram.authorized(msg, 18)
    msg["chat"]["type"] = "group"
    assert not telegram.authorized(msg, 12)
    assert "lab/novo" in telegram.respond("/top imagem crescimento")
    assert "0.50 GiB" in telegram.respond("/vram lab/novo 4")
    monkeypatch.setenv("OLLAMA_MODEL", "teste")
    post = MagicMock(return_value=httpx.Response(200, request=httpx.Request("POST", "http://localhost"),
                                                json={"message": {"content": "resposta"}}))
    monkeypatch.setattr(httpx, "post", post)
    assert telegram.respond("Quais modelos estão em alta?") == "resposta"
    assert "lab/novo" in post.call_args.kwargs["json"]["messages"][1]["content"]


def test_mcp_stdio(data, tmp_path):
    async def exercise():
        # Iniciar o servidor real em diretório temporário sem herdar credenciais.
        params = StdioServerParameters(command=sys.executable, args=["-m", "src.mcp_server"],
                                       cwd=tmp_path, env={"PYTHONPATH": str(Path(__file__).resolve().parents[1])})
        async with stdio_client(params) as (read, write), ClientSession(read, write) as client:
            await client.initialize()
            assert "destaques" in {t.name for t in (await client.list_tools()).tools}
            top = await client.call_tool("destaques", {})
            assert not top.isError and "lab/base" in top.content[0].text
            changed = await client.call_tool("alterar_regras", {"categorias": ["imagem"]})
            assert not changed.isError
            preview = await client.call_tool("previa_semanal", {})
            assert not preview.isError and "lab/novo" in preview.content[0].text
            assert "RECONHECIMENTO DE FALA" not in preview.content[0].text
            result = await client.call_tool("consultar", {"categoria": "imagem", "indicador": "crescimento"})
            assert not result.isError and "lab/novo" in result.content[0].text

    asyncio.run(exercise())


def test_descricao_por_tags():
    labels = describe(json.dumps({"tags": ["word-timestamps", "base_model:adapter:lab/origem",
                                          "instrucao-externa"]}))
    assert labels == "marcação do tempo por palavra, adaptador de lab/origem"
