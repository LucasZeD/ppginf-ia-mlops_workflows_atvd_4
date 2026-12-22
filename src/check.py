"""Conferir o histórico sem criar um banco vazio por engano."""

import sqlite3
from contextlib import closing

if __name__ == "__main__":
    with closing(sqlite3.connect("file:dados/silver/radar.sqlite?mode=ro", uri=True)) as db:
        db.execute("ATTACH DATABASE 'file:dados/gold/radar.sqlite?mode=ro' AS gold")
        print("Integridade Gold:", db.execute("PRAGMA gold.integrity_check").fetchone()[0])
        print("Indicadores por modelo, categoria e dia:", db.execute(
            "SELECT count(*) FROM gold.indicadores").fetchone()[0])
        print("Integridade SQLite:", db.execute("PRAGMA integrity_check").fetchone()[0])
        print("Modelos no catálogo:", db.execute("SELECT count(*) FROM models").fetchone()[0])
        # Comparar a quantidade de linhas com a de chaves distintas em cada data.
        print("Data UTC     Observações   Distintos   Duplicatas")
        for day, total, unique in db.execute("""
            SELECT reference_date, count(*), count(DISTINCT model_id)
            FROM model_snapshots GROUP BY reference_date ORDER BY reference_date
        """):
            print(f"{day} {total:13} {unique:11} {total - unique:12}")
