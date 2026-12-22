"""Orquestrar a coleta diária do ModelRadar."""

import os
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
from prefect import flow, task
from prefect.schedules import Cron

from src.bronze import collect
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


if __name__ == "__main__":
    # Serializar execuções para proteger o banco local e os arquivos diários.
    radar.serve(name="diario", limit=1, global_limit=1, pause_on_shutdown=False,
                schedule=Cron(os.getenv("RADAR_CRON", "0 8 * * *"), timezone="America/Sao_Paulo"))
