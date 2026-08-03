# ⚫⚪ Atlético Data Engineering

Pipeline de dados end-to-end sobre o Clube Atlético Mineiro: ingestão de
partidas, elenco e valor de mercado, transformação e um dashboard de
performance.

Projeto de portfólio construído para demonstrar um fluxo completo de
engenharia de dados — não só um script solto, mas um pipeline
orquestrado, testado e versionado, do jeito que rodaria em produção.

## Arquitetura

```
                    ┌──────────────────────┐
                    │   API-Football        │  partidas, elenco, tabela
                    │   Transfermarkt (scrp) │  valor de mercado
                    └──────────┬─────────────┘
                               │  (Python: requests / BeautifulSoup)
                               ▼
                    ┌──────────────────────┐
                    │  data/raw/  (JSON)     │  camada bronze
                    └──────────┬─────────────┘
                               │  load_to_warehouse.py
                               ▼
                    ┌──────────────────────┐
                    │  Postgres: schema raw  │  JSONB bruto
                    └──────────┬─────────────┘
                               │  dbt run (staging → marts)
                               ▼
                    ┌──────────────────────┐
                    │  Postgres: staging/    │  camada silver/gold
                    │  marts                 │
                    └──────────┬─────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Streamlit Dashboard   │
                    └──────────────────────┘

      Tudo orquestrado diariamente por uma DAG do Airflow
```

## Stack

| Camada | Ferramenta |
|---|---|
| Ingestão | Python (`requests`, `BeautifulSoup`) |
| Orquestração | Apache Airflow |
| Armazenamento | PostgreSQL (raw JSONB → staging → marts) |
| Transformação | dbt |
| Visualização | Streamlit + Plotly |
| Infra | Docker Compose |
| CI | GitHub Actions (lint + testes) |

## Estrutura do repositório

```
atletico-data-eng/
├── ingestion/              # extração (API + scraping) e carga no DW
│   ├── api_football_client.py
│   ├── transfermarkt_scraper.py
│   └── load_to_warehouse.py
├── dags/
│   └── atletico_pipeline_dag.py   # DAG do Airflow
├── dbt_atletico/
│   ├── models/staging/     # parsing do JSON bruto
│   ├── models/marts/       # tabelas analíticas (desempenho, elenco)
│   └── dbt_project.yml
├── dashboard/
│   └── app.py               # dashboard Streamlit
├── tests/                   # testes unitários (pytest)
├── docker-compose.yml
└── requirements.txt
```

