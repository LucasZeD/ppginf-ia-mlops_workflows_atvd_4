"""Verificar o histórico com amostras locais e datas fixas."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from src.bronze import collect, publish
from src.gold import report
from src.silver import normalize, persist


@pytest.fixture
def sample():
    return json.loads(Path(__file__).with_name("amostra.json").read_text())


def save(root, day, sample):
    path = root / "bronze" / f"{day}.json"
    publish(path, json.dumps({"reference_date": day, "responses": sample}))
    return persist(path)


def test_normalizar_e_reunir_categorias(sample):
    models = normalize(sample)
    assert len(models) == 2
    assert models["lab/alpha"]["categories"] == list(sample)
    assert models["lab/alpha"]["license"] == ["mit"]
    assert models["lab/alpha"]["formats"] == ["gguf"]
    assert models["lab/beta"]["downloads"] is None
    assert models["lab/beta"]["createdAt"] is None


def test_repetir_dia_e_atualizar_contador(tmp_path, sample):
    day = "2025-04-03"
    save(tmp_path, day, sample)
    sample["text-generation"][0]["downloads"] = 0
    database = save(tmp_path, day, sample)
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM models").fetchone() == (2,)
        assert db.execute("SELECT count(*), sum(downloads) FROM model_snapshots").fetchone() == (2, 0)
    text = report(database, day, 2).read_text()
    assert "linha de base" in text and "primeira observação" not in text
    assert "criado na data" in text and "https://huggingface.co/lab/alpha" in text


def test_nova_data_e_retorno_apos_ausencia(tmp_path, sample):
    save(tmp_path, "2025-04-03", sample)
    save(tmp_path, "2025-04-04", {"text-generation": [{"id": "lab/gama"}]})
    sample["text-generation"][0].update(sha="b", downloads=16)
    sample["text-generation"].append({"id": "lab/delta"})
    database = save(tmp_path, "2025-04-05", sample)
    text = report(database, "2025-04-05", 3).read_text()
    assert "revisão, downloads +2" in text and "primeira observação" in text
    assert "criado na data" not in text
    assert text.index("lab/alpha") < text.index("lab/beta")
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM models").fetchone() == (4,)
        assert db.execute("SELECT count(*) FROM model_snapshots").fetchone() == (6,)


def test_referencia_retroativa_preservar_estado_atual(tmp_path, sample):
    save(tmp_path, "2025-04-05", sample)
    sample["text-generation"][0]["downloads"] = 1
    database = save(tmp_path, "2025-04-04", sample)
    with closing(sqlite3.connect(database)) as db:
        row = db.execute("SELECT * FROM models WHERE model_id = 'lab/alpha'").fetchone()
        assert row[1:3] == ("2025-04-04", "2025-04-05")
        assert json.loads(row[3])["downloads"] == 14


@pytest.mark.parametrize("limit", [0, 101])
def test_recusar_volume_fora_do_intervalo(tmp_path, limit):
    with pytest.raises(ValueError):
        collect(tmp_path, "2025-04-03", limit)
