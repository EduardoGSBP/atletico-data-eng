"""
DAG principal do pipeline de dados do Atlético Mineiro.

Fluxo:
1. extract_fixtures_api        -> ingestion/api_football_client.py
2. extract_elenco_transfermarkt -> ingestion/transfermarkt_scraper.py
3. load_raw_to_warehouse       -> sobe os JSON da camada raw para o DW (Postgres/BigQuery)
4. dbt_run                     -> transforma staging -> marts
5. dbt_test                    -> valida qualidade dos dados

Agenda: todo dia às 6h da manhã (horário de Brasília), antes de qualquer
jogo do dia ser disputado.
"""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "ingestion"))

from api_football_client import run_full_extraction  # noqa: E402
from transfermarkt_scraper import scrape_elenco, save_elenco  # noqa: E402


default_args = {
    "owner": "data-eng-atletico",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="atletico_data_pipeline",
    description="Pipeline diário de dados do Clube Atlético Mineiro",
    default_args=default_args,
    schedule="0 9 * * *",  # 09:00 UTC = 06:00 em Brasília (chamava-se schedule_interval até o Airflow 2)
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["atletico", "futebol", "portfolio"],
) as dag:

    def _extract_api():
        run_full_extraction()

    def _extract_transfermarkt():
        elenco = scrape_elenco()
        if elenco:
            save_elenco(elenco)

    extract_fixtures_api = PythonOperator(
        task_id="extract_fixtures_api",
        python_callable=_extract_api,
    )

    extract_elenco_transfermarkt = PythonOperator(
        task_id="extract_elenco_transfermarkt",
        python_callable=_extract_transfermarkt,
    )

    load_raw_to_warehouse = BashOperator(
        task_id="load_raw_to_warehouse",
        bash_command=(
            "python /opt/airflow/ingestion/load_to_warehouse.py "
            "--date {{ ds }}"
        ),
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            "cd /opt/airflow/dbt_atletico && "
            "dbt run --profiles-dir ."
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            "cd /opt/airflow/dbt_atletico && "
            "dbt test --profiles-dir ."
        ),
    )

    [extract_fixtures_api, extract_elenco_transfermarkt] >> load_raw_to_warehouse >> dbt_run >> dbt_test
