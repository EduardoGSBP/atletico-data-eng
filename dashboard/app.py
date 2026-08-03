"""
Dashboard de Performance do Atlético Mineiro.

Roda com: streamlit run dashboard/app.py

Lê diretamente das tabelas mart_* do data warehouse (Postgres), que já
vêm limpas e agregadas pelo dbt — o dashboard não faz nenhuma lógica de
negócio, só apresenta.
"""

import os

import pandas as pd
import plotly.express as px
import psycopg2
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Painel Atlético Mineiro | Data",
    page_icon="⚫⚪",
    layout="wide",
)

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": os.getenv("POSTGRES_PORT", "5432"),
    "dbname": os.getenv("POSTGRES_DB", "atletico_dw"),
    "user": os.getenv("POSTGRES_USER", "atletico"),
    "password": os.getenv("POSTGRES_PASSWORD", "atletico"),
}


@st.cache_data(ttl=3600)
def load_table(query: str) -> pd.DataFrame:
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        return pd.read_sql(query, conn)
    finally:
        conn.close()


st.title("⚫⚪ Painel de Performance — Atlético Mineiro")
st.caption("Pipeline: API-Football + Transfermarkt → Airflow → dbt → Postgres → Streamlit")

# --- Filtros ---
temporadas_df = load_table(
    "select distinct season from marts.mart_desempenho_partidas order by season desc"
)

if temporadas_df.empty:
    st.warning(
        "Ainda não há partidas carregadas no banco. Isso geralmente significa "
        "que a extração da API não retornou nenhuma partida para o Atlético-MG "
        "na temporada atual — confira os dados brutos (schema `raw`) ou os "
        "logs da task `extract_fixtures_api` no Airflow."
    )
    st.stop()

temporada_selecionada = st.sidebar.selectbox(
    "Temporada", temporadas_df["season"].tolist()
)

# --- KPIs ---
resumo = load_table(
    f"""
    select * from marts.mart_resumo_temporada
    where season = {temporada_selecionada}
    """
)

if not resumo.empty:
    total = resumo.groupby("season")[["jogos", "vitorias", "empates", "derrotas",
                                       "gols_marcados", "gols_sofridos"]].sum().reset_index()
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Jogos", int(total["jogos"].iloc[0]))
    col2.metric("Vitórias", int(total["vitorias"].iloc[0]))
    col3.metric("Empates", int(total["empates"].iloc[0]))
    col4.metric("Derrotas", int(total["derrotas"].iloc[0]))
    saldo = int(total["gols_marcados"].iloc[0] - total["gols_sofridos"].iloc[0])
    col5.metric("Saldo de gols", saldo)

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Aproveitamento: casa vs fora")
        fig = px.bar(
            resumo, x="mando_de_campo", y="aproveitamento_pct",
            color="mando_de_campo", text="aproveitamento_pct",
            labels={"mando_de_campo": "Mando de campo", "aproveitamento_pct": "Aproveitamento (%)"},
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.subheader("Gols marcados vs sofridos")
        fig2 = px.bar(
            resumo, x="mando_de_campo", y=["gols_marcados", "gols_sofridos"],
            barmode="group",
        )
        st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("Sem dados para essa temporada ainda. Rode o pipeline de ingestão primeiro.")

st.divider()

# --- Últimos jogos ---
st.subheader("Últimos jogos")
ultimos_jogos = load_table(
    f"""
    select match_datetime, adversario, mando_de_campo,
           gols_atletico, gols_adversario, resultado
    from marts.mart_desempenho_partidas
    where season = {temporada_selecionada} and status_short = 'FT'
    order by match_datetime desc
    limit 10
    """
)
st.dataframe(ultimos_jogos, use_container_width=True, hide_index=True)

st.divider()

# --- Valor de mercado do elenco ---
st.subheader("Valor de mercado do elenco por posição")
valor_elenco = load_table("select * from marts.mart_valor_elenco order by valor_total desc")
if not valor_elenco.empty:
    fig3 = px.bar(
        valor_elenco, x="posicao", y="valor_total",
        text="qtd_jogadores",
        labels={"posicao": "Posição", "valor_total": "Valor total de mercado"},
    )
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("Sem dados de valor de mercado ainda. Rode o scraper do Transfermarkt.")
