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

## Como rodar localmente

### 1. Pré-requisitos
- Docker e Docker Compose
- Uma chave gratuita da [API-Football](https://www.api-football.com/) (RapidAPI ou site oficial)

### 2. Configurar variáveis de ambiente
```bash
cp .env.example .env
# edite o .env e cole sua API_FOOTBALL_KEY
```

### 3. Subir a infraestrutura
```bash
docker-compose up airflow-init   # roda uma vez, cria usuário admin/admin
docker-compose up -d
```

- Airflow UI: http://localhost:8080 (admin/admin)
- Dashboard: http://localhost:8501
- Postgres DW: localhost:5433

### 4. Rodar o pipeline manualmente (sem esperar o schedule)
Na Airflow UI, ative a DAG `atletico_data_pipeline` e dispare uma execução manual (▶).

Ou, para testar só a parte de ingestão sem subir o Airflow inteiro:
```bash
pip install -r requirements.txt
python ingestion/api_football_client.py
python ingestion/transfermarkt_scraper.py
```

### 5. Rodar dbt manualmente
```bash
cd dbt_atletico
dbt run --profiles-dir .
dbt test --profiles-dir .
```

## Testes

```bash
pytest tests/ -v
```

## Decisões de design (e por quê)

- **Raw em JSONB, não em colunas desde o início**: a API pode mudar o
  schema a qualquer momento. Guardar o payload bruto em JSONB e só
  fazer o parsing na camada staging (dbt) significa que a ingestão
  nunca quebra por causa de um campo novo/removido da API.
- **dbt para transformação, não Python puro**: SQL versionado, testável
  (`dbt test`) e com lineage automático (`dbt docs generate`) — mais
  fácil de auditar do que lógica de transformação espalhada em scripts.
- **Airflow em vez de cron**: retries automáticos, visibilidade de
  falhas, e um DAG que documenta as dependências entre as etapas.

## Próximos passos (roadmap)

- [ ] Adicionar dados de xG (Expected Goals) via API paga ou FBref
- [ ] Modelo de previsão de resultado (probabilidade de vitória) com scikit-learn
- [ ] Migrar staging para incremental (dbt `incremental` materialization) conforme o histórico cresce
- [ ] Deploy do dashboard no Streamlit Cloud + Airflow em uma VM/Cloud Composer
- [ ] Alertas no Slack/Telegram quando o pipeline falhar

## Licença

MIT — projeto de estudo, sem vínculo oficial com o Clube Atlético Mineiro.
