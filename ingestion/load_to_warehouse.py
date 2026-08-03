"""
Carrega os arquivos JSON da camada raw (data/raw/<data>/*.json) para
tabelas "landing" no Postgres, prontas para o dbt transformar.

Estratégia: cada JSON vira uma tabela raw_<nome> com uma coluna
`payload` (JSONB) + metadata de carga. O dbt (staging models) faz o
parsing/flatten depois — assim a ingestão nunca quebra por causa de
mudança de schema da API (padrão comum em pipelines de dados).
"""

import argparse
import json
import logging
import os
from datetime import datetime
from pathlib import Path

import psycopg2
from psycopg2.extras import Json
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

RAW_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": os.getenv("POSTGRES_PORT", "5432"),
    "dbname": os.getenv("POSTGRES_DB", "atletico_dw"),
    "user": os.getenv("POSTGRES_USER", "atletico"),
    "password": os.getenv("POSTGRES_PASSWORD", "atletico"),
}


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def ensure_table(cur, table_name: str):
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS raw.{table_name} (
            id SERIAL PRIMARY KEY,
            payload JSONB NOT NULL,
            source_file TEXT NOT NULL,
            extraction_date DATE NOT NULL,
            loaded_at TIMESTAMP DEFAULT NOW()
        );
        """
    )


def load_file(conn, file_path: Path, extraction_date: str):
    table_name = f"raw_{file_path.stem}"
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    with conn.cursor() as cur:
        cur.execute("CREATE SCHEMA IF NOT EXISTS raw;")
        ensure_table(cur, table_name)
        cur.execute(
            f"""
            INSERT INTO raw.{table_name} (payload, source_file, extraction_date)
            VALUES (%s, %s, %s);
            """,
            (Json(data), str(file_path), extraction_date),
        )
    conn.commit()
    logger.info(f"Carregado {file_path.name} -> raw.{table_name}")


def main(extraction_date: str):
    day_dir = RAW_DATA_DIR / extraction_date
    if not day_dir.exists():
        logger.warning(f"Nenhum dado encontrado para {extraction_date} em {day_dir}")
        return

    conn = get_connection()
    try:
        for json_file in day_dir.glob("*.json"):
            load_file(conn, json_file, extraction_date)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--date",
        default=datetime.now().strftime("%Y-%m-%d"),
        help="Data de extração no formato YYYY-MM-DD (padrão: hoje)",
    )
    args = parser.parse_args()
    main(args.date)
