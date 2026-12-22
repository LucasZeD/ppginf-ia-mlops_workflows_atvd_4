"""Exercitar o motor do Prefect com respostas HTTP controladas."""

from datetime import date

import httpx
import pytest
from prefect.testing.utilities import prefect_test_harness

from src import flow
from src.bronze import API, CATEGORIES, SORTS, publish


@pytest.fixture(scope="module")
def server():
    # Isolar os estados de teste do histórico exibido na interface de demonstração.
    with prefect_test_harness():
        yield


@pytest.mark.parametrize("codes, success", [
    ([503, 200], True),
    ([429, 200], True),
    ([503, 503, 503], False),
    ([400], False),
    ([200], False),
])
def test_tentativas_e_preservacao(server, monkeypatch, tmp_path, codes, success):
    calls = []
    original = httpx.Client.get

    def respond(client, url, **kwargs):
        if url != API:
            return original(client, url, **kwargs)
        calls.append(kwargs["params"]["pipeline_tag"])
        code = codes[min(len(calls), len(codes)) - 1]
        payload = [{"id": "lab/modelo"}] if success else []
        return httpx.Response(code, request=httpx.Request("GET", API), json=payload)

    monkeypatch.setattr(httpx.Client, "get", respond)
    monkeypatch.setattr(flow, "DATA", tmp_path)
    # Encurtar somente a espera para manter a decisão de retry a cargo do Prefect.
    monkeypatch.setattr(flow, "bronze", flow.bronze.with_options(retry_delay_seconds=0))
    prior = tmp_path / "bronze/2025-04-03.json"
    publish(prior, "coleta anterior")
    state = flow.radar(date(2025, 4, 3), 1, return_state=True)
    print(f"HTTP {codes} | consultas {len(calls)} | estado {state.name}")
    if success:
        assert state.is_completed()
        assert len(calls) == len(CATEGORIES) * len(SORTS) + 1
        assert (tmp_path / "gold/2025-04-03.md").exists()
    else:
        assert state.is_failed()
        assert len(calls) == len(codes)
        assert prior.read_text() == "coleta anterior"
        assert not (tmp_path / "silver").exists()
        assert not (tmp_path / "gold").exists()
