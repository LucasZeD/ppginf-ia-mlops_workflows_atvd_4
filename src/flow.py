"""Orquestrar a coleta diária do ModelRadar."""

import os
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
from prefect import flow, serve, task
from prefect.schedules import Cron

from src.bronze import collect
from src.briefing import weekly
from src.gold import report
from src.silver import persist

DATA = Path("dados")


def transient(task, task_run, state):
    # Repetir somente falhas de transporte, espera, limite de acesso ou servidor.
    try:
        state.result()
    except httpx.HTTPStatusError as error:
        code = error.response.status_code
        return code in (408, 429) or 500 <= code < 600
    except httpx.TransportError:
        return True
    except Exception:
        return False
    return False


bronze = task(collect, name="Bronze", retries=2, retry_delay_seconds=[3, 10],
              retry_condition_fn=transient, cache_policy=None)
silver = task(persist, name="Silver", cache_policy=None)
gold = task(report, name="Gold", cache_policy=None)


@flow(name="ModelRadar", log_prints=True)
def radar(reference_date: date | None = None, limit: int = 10) -> str:
    """Coletar modelos por tarefa e comparar as observações diárias."""
    # Fixar a data uma única vez para evitar a troca de dia entre tarefas.
    day = (reference_date or datetime.now(UTC).date()).isoformat()
    print(f"Referência UTC {day} | limite por categoria {limit}")
    raw = bronze(DATA, day, limit)
    database = silver(raw)
    return str(gold(database, day, limit))


@flow(name="Boletim", log_prints=True)
def bulletin():
    """Gerar o resumo semanal e enviar somente com autorização na configuração local."""
    result = weekly(send=True)
    print(result)
    return result


if __name__ == "__main__":
    # Compartilhar o executor e serializar a coleta e a publicação semanal.
    zone = "America/Sao_Paulo"
    serve(
        radar.to_deployment(name="diario", concurrency_limit=1,
                            schedule=Cron(os.getenv("RADAR_CRON", "0 8 * * *"), timezone=zone)),
        bulletin.to_deployment(name="semanal", concurrency_limit=1,
                               schedule=Cron(os.getenv("BOLETIM_CRON", "0 9 * * 1"), timezone=zone)),
        limit=1, pause_on_shutdown=False,
    )
