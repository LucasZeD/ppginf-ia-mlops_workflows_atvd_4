"""Materializar indicadores na Gold e consultar os mesmos critérios em todos os canais."""

import json
import re
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from src.bronze import CATEGORIES

INDICATORS = {
    "popularidade": "Mais baixados",
    "tendencias": "Tendências do Hub",
    "crescimento": "Maior alta diária de downloads",
    "lancamentos": "Repositórios criados no período",
}
ORDER = {
    "popularidade": "downloads",
    "tendencias": "trending_score",
    "crescimento": "delta",
    "lancamentos": "created_at",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS indicadores (
    reference_date TEXT, category TEXT, model_id TEXT,
    downloads INTEGER, likes INTEGER, trending_score INTEGER,
    created_at TEXT, previous_date TEXT, delta INTEGER, growth_pct REAL,
    parameters INTEGER, weight_bytes INTEGER, license TEXT, formats TEXT,
    descricao TEXT, revision TEXT,
    PRIMARY KEY (reference_date, category, model_id)
);
CREATE TABLE IF NOT EXISTS arquivos (
    model_id TEXT, revision TEXT, filename TEXT, size_bytes INTEGER,
    PRIMARY KEY (model_id, revision)
);
CREATE VIEW IF NOT EXISTS tendencias AS
    SELECT * FROM indicadores WHERE trending_score > 0;
CREATE VIEW IF NOT EXISTS crescimento AS
    SELECT * FROM indicadores WHERE delta > 0;
CREATE VIEW IF NOT EXISTS lancamentos AS
    SELECT * FROM indicadores WHERE date(created_at) = reference_date;
"""


def describe(metadata):
    # Usar somente marcadores conhecidos e a linhagem explícita informada no Hub.
    tags = json.loads(metadata).get("tags", [])
    features = {
        "comfyui": "integração com ComfyUI", "fp8": "precisão FP8",
        "invoices": "leitura de faturas", "layoutlm": "análise do layout com LayoutLM",
        "donut": "arquitetura Donut", "vision-encoder-decoder": "codificador visual e decodificador",
        "voice-cloning": "clonagem de voz", "multilingual-tts": "síntese multilíngue",
        "coqui": "ecossistema Coqui", "ctranslate2": "execução com CTranslate2",
        "wav2vec2": "arquitetura Wav2Vec2", "ja": "japonês", "whisper": "família Whisper",
        "image-to-video": "animação de imagens", "diffusers": "integração com Diffusers",
        "onnx": "formato ONNX", "tflite": "formato TFLite",
        "speaker-diarization": "identificação de quem fala em cada trecho",
        "word-timestamps": "marcação do tempo por palavra",
        "ocr": "reconhecimento de caracteres", "image-editing": "edição de imagens",
        "controlnet": "controle da composição de imagens", "reasoning": "raciocínio",
        "tool-use": "uso de ferramentas", "conversational": "conversação",
        "agentic-coding": "programação assistida", "ti2v": "vídeo a partir de texto ou imagem",
        "lora": "adaptação LoRA", "pt": "português", "coreml": "Core ML",
        "apple-silicon": "Apple Silicon", "gguf": "formato GGUF",
    }
    details = [label for tag, label in features.items() if tag in tags]
    for tag in tags:
        match = re.fullmatch(r"base_model:(finetune|adapter|quantized):([\w./-]+)", tag)
        if match:
            kind = {"finetune": "ajuste de", "adapter": "adaptador de", "quantized": "quantização de"}
            details.append(f"{kind[match[1]]} {match[2]}")
            break
    return ", ".join(details)


def materialize(silver: Path) -> Path:
    # Anexar o banco de origem para consultar a Silver sem duplicar os JSONs na Gold.
    target = silver.parents[1] / "gold" / "radar.sqlite"
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(target)) as db, db:
        db.execute("ATTACH DATABASE ? AS silver", (str(silver),))
        db.executescript(SCHEMA)
        fields = {r[1] for r in db.execute("PRAGMA table_info(indicadores)")}
        if "descricao" not in fields:
            db.execute("ALTER TABLE indicadores ADD COLUMN descricao TEXT")
        if "revision" not in fields:
            db.execute("ALTER TABLE indicadores ADD COLUMN revision TEXT")
        db.create_function("describe_model", 1, describe)
        # Recalcular o histórico pequeno em transação para incorporar datas retroativas.
        # Comparar somente dias consecutivos para evitar uma alta artificial após lacunas.
        db.execute("DELETE FROM indicadores")
        db.execute("""
            INSERT INTO indicadores
            SELECT s.reference_date, c.value, s.model_id, s.downloads, s.likes,
                   json_extract(s.metadata, '$.trendingScore'),
                   json_extract(s.metadata, '$.createdAt'), p.reference_date,
                   s.downloads - p.downloads,
                   round(100.0 * (s.downloads - p.downloads) / nullif(p.downloads, 0), 2),
                   json_extract(s.metadata, '$.parameters'),
                   json_extract(s.metadata, '$.weight_bytes'),
                   json_extract(s.metadata, '$.license'), json_extract(s.metadata, '$.formats'),
                   describe_model(s.metadata), json_extract(s.metadata, '$.sha')
            FROM silver.model_snapshots s
            JOIN json_each(s.metadata, '$.categories') c
            LEFT JOIN silver.model_snapshots p ON p.model_id = s.model_id
                AND p.reference_date = date(s.reference_date, '-1 day')
        """)
    return target


def read_db(path: Path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def ranking(db, end, category, indicator, limit=3, days=1):
    """Selecionar o melhor registro de cada modelo no período informado."""
    if category not in CATEGORIES or indicator not in ORDER or not 1 <= limit <= 100:
        raise ValueError("Conferir categoria, indicador e limite.")
    start = (date.fromisoformat(end) - timedelta(days=days - 1)).isoformat()
    # Restringir os identificadores SQL ao mapa fixo e parametrizar os valores.
    column = ORDER[indicator]
    condition = {
        "popularidade": "downloads IS NOT NULL",
        "tendencias": "trending_score > 0",
        "crescimento": "delta > 0",
        "lancamentos": "date(created_at) BETWEEN :start AND :end",
    }[indicator]
    rows = db.execute(f"""
        WITH ranked AS (
            SELECT *, row_number() OVER (
                PARTITION BY model_id ORDER BY {column} DESC, reference_date DESC
            ) AS position
            FROM indicadores WHERE category = :category
              AND reference_date BETWEEN :start AND :end AND {condition}
        )
        SELECT * FROM ranked LEFT JOIN arquivos USING (model_id, revision)
        WHERE position = 1 ORDER BY {column} DESC, likes DESC, model_id LIMIT :limit
    """, dict(start=start, end=end, category=category, limit=limit))
    return [dict(row) for row in rows]


def metric(row, indicator):
    if indicator == "lancamentos":
        return row["created_at"][:10]
    if indicator == "crescimento":
        pct = row["growth_pct"]
        return f"+{row['delta']} ({pct:+.2f}%)" if pct is not None else f"+{row['delta']} (base zero)"
    if indicator == "tendencias":
        return f"score {row['trending_score']}"
    return f"{row['downloads']} downloads"


def memory(row, bits=None):
    """Estimar somente os pesos, sem garantir que o modelo caiba na GPU."""
    if bits is not None and bits not in (4, 8, 16, 32):
        raise ValueError("Usar 4, 8, 16 ou 32 bits.")
    if bits is None:
        size = row["weight_bytes"]
        source = "arquivos SafeTensors"
    else:
        size = row["parameters"] * bits / 8 if row["parameters"] else None
        source = f"hipótese de {bits} bits por parâmetro"
    if not size:
        return "Sem metadados suficientes para estimar a memória dos pesos."
    return (f"Pesos ≈ {size / 2**30:.2f} GiB ({source}). "
            "Reservar memória adicional para contexto, ativações e execução.")
