"""Gerar um boletim de sete dias com preferências locais e entrega opcional."""

import json
import os
import smtplib
import sqlite3
import ssl
from contextlib import closing
from datetime import UTC, date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

from src.analytics import INDICATORS, ranking, read_db
from src.newsletter import render
from src.bronze import CATEGORIES, publish

ROOT = Path("dados")
ALIASES = {
    "llm": "text-generation", "stt": "automatic-speech-recognition",
    "tts": "text-to-speech", "docs": "document-question-answering",
    "imagem": "text-to-image", "video": "text-to-video",
}
PURPOSE = {
    "text-generation": "Gerar texto a partir de uma instrução ou prefixo.",
    "automatic-speech-recognition": "Transcrever áudio em texto.",
    "text-to-speech": "Sintetizar fala a partir de texto.",
    "document-question-answering": "Responder a perguntas sobre páginas de documentos.",
    "text-to-image": "Criar imagens a partir de descrições.",
    "text-to-video": "Gerar sequências de vídeo a partir de descrições.",
}
DEFAULTS = {"categorias": list(ALIASES), "indicadores": list(INDICATORS), "limite": 1}


def config():
    # Separar preferências e entregas do banco analítico reconstruído pelo fluxo.
    path = ROOT / "config" / "alertas.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS preferences (id INTEGER PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS deliveries (week TEXT PRIMARY KEY, status TEXT);
    """)
    return db


def preferences(categorias=None, indicadores=None, limite=None):
    with closing(config()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT value FROM preferences WHERE id=1").fetchone()
        rules = json.loads(row[0]) if row else DEFAULTS.copy()
        for key, selected, allowed in [("categorias", categorias, ALIASES),
                                       ("indicadores", indicadores, INDICATORS)]:
            if selected is not None:
                if not selected or not set(selected).issubset(allowed):
                    raise ValueError(f"Escolher {key} entre {', '.join(allowed)}.")
                rules[key] = list(dict.fromkeys(selected))
        if limite is not None:
            if type(limite) is not int or not 1 <= limite <= 5:
                raise ValueError("Escolher de 1 a 5 resultados.")
            rules["limite"] = limite
        if any(value is not None for value in (categorias, indicadores, limite)):
            db.execute("INSERT OR REPLACE INTO preferences VALUES (1, ?)", (json.dumps(rules),))
        return rules


def analytics():
    path = ROOT / "gold" / "radar.sqlite"
    if not path.is_file():
        raise ValueError("Executar primeiro a coleta diária do ModelRadar.")
    return read_db(path)


def period(end=None):
    last = end or datetime.now(UTC).date()
    return (last - timedelta(days=6)).isoformat(), last.isoformat()


def edition(end=None):
    start, stop = period(end)
    rules = preferences()
    with closing(analytics()) as db:
        dates = db.execute("""
            SELECT DISTINCT reference_date FROM indicadores
            WHERE reference_date BETWEEN ? AND ? ORDER BY reference_date
        """, (start, stop)).fetchall()
        if not dates:
            raise ValueError("Sem dados na semana. Conferir a coleta antes de enviar.")
        sections = []
        for alias in rules["categorias"]:
            category = ALIASES[alias]
            for indicator in rules["indicadores"]:
                rows = ranking(db, stop, category, indicator, rules["limite"], 7)
                if rows:
                    sections.append((CATEGORIES[category], indicator, rows))
    return render(start, stop, len(dates), sections)


def digest(end=None):
    return edition(end)[0]


def deliver(body: str, end: date, html: str):
    # Restringir o destinatário à configuração local e reservar uma entrega por semana ISO.
    if os.getenv("RADAR_EMAIL") != "1":
        return "Envio desativado. Prévia disponível localmente."
    host, user, password, recipient = (os.environ[k] for k in
                                       ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "RADAR_TO"))
    if not all((host, user, password, recipient)):
        raise ValueError("Completar a configuração de SMTP.")
    week = end.strftime("%G-W%V")
    msg = EmailMessage()
    msg["Subject"] = f"ModelRadar | Destaques de {week}"
    msg["From"], msg["To"] = user, recipient
    msg.set_content(body)
    msg.add_alternative(html, subtype="html")
    with closing(config()) as db:
        with db:
            claimed = db.execute("INSERT OR IGNORE INTO deliveries VALUES (?, 'reservado')", (week,))
            if not claimed.rowcount:
                status = db.execute("SELECT status FROM deliveries WHERE week=?", (week,)).fetchone()[0]
                if status != "enviado":
                    raise RuntimeError("Entrega pendente de conferência no SMTP. Evitar reenvio duplicado.")
                return "Boletim já enviado nesta semana."
        attempted = False
        try:
            with smtplib.SMTP_SSL(host, int(os.getenv("SMTP_PORT", "465")),
                                  context=ssl.create_default_context(), timeout=30) as smtp:
                smtp.login(user, password)
                attempted = True
                smtp.send_message(msg, to_addrs=[recipient])
                with db:
                    db.execute("UPDATE deliveries SET status='enviado' WHERE week=?", (week,))
        except Exception:
            # Liberar a reserva apenas quando a mensagem ainda não tiver sido submetida.
            if not attempted:
                with db:
                    db.execute("DELETE FROM deliveries WHERE week=?", (week,))
            raise
    return "Boletim enviado."


def weekly(send=False):
    end = datetime.now(UTC).date()
    body, html = edition(end)
    path = ROOT / "gold" / f"semana-{end}.txt"
    publish(path, body)
    publish(path.with_suffix(".html"), html)
    return f"{path} | {deliver(body, end, html)}" if send else str(path)


if __name__ == "__main__":
    print(weekly())
