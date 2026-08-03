"""
Scraper do Transfermarkt para dados que a API-Football não cobre bem:
valor de mercado do elenco, histórico de transferências com valores,
contratos.

IMPORTANTE:
- Respeite o robots.txt e os Termos de Uso do Transfermarkt.
- Use um intervalo entre requisições (rate limiting manual) para não
  sobrecarregar o site.
- Este scraper é para fins de estudo/portfólio. Para uso comercial,
  considere a API paga do Transfermarkt via RapidAPI.

Página alvo: elenco do Atlético Mineiro no Transfermarkt
https://www.transfermarkt.com.br/atletico-mineiro/startseite/verein/330
"""

import time
import logging
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, asdict
import json

import requests
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

RAW_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# Transfermarkt bloqueia user-agents genéricos de bots
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

ATLETICO_MG_URL = "https://www.transfermarkt.com.br/atletico-mineiro/startseite/verein/330"
REQUEST_DELAY_SECONDS = 3  # educado com o servidor


@dataclass
class JogadorElenco:
    nome: str
    posicao: str
    idade: str
    nacionalidade: str
    valor_mercado: str
    extraido_em: str


def _fetch(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    time.sleep(REQUEST_DELAY_SECONDS)
    return BeautifulSoup(resp.text, "html.parser")


def scrape_elenco(url: str = ATLETICO_MG_URL) -> list[JogadorElenco]:
    """Extrai o elenco atual com valor de mercado.

    NOTA: a estrutura HTML do Transfermarkt muda com frequência.
    Os seletores abaixo são um ponto de partida — inspecione a página
    (F12) e ajuste os seletores CSS antes de rodar em produção.
    """
    soup = _fetch(url)
    jogadores = []
    extraido_em = datetime.now().isoformat()

    tabela = soup.select_one("table.items")
    if not tabela:
        logger.warning(
            "Tabela de elenco não encontrada — o site pode ter mudado o "
            "layout ou bloqueado a requisição. Ajuste os seletores."
        )
        return jogadores

    linhas = tabela.select("tr.odd, tr.even")
    for linha in linhas:
        try:
            nome_tag = linha.select_one("td.hauptlink a")
            posicao_tag = linha.select_one("td:nth-of-type(5)")
            idade_tag = linha.select_one("td.zentriert:nth-of-type(3)")
            valor_tag = linha.select_one("td.rechts.hauptlink")

            jogadores.append(
                JogadorElenco(
                    nome=nome_tag.get_text(strip=True) if nome_tag else "",
                    posicao=posicao_tag.get_text(strip=True) if posicao_tag else "",
                    idade=idade_tag.get_text(strip=True) if idade_tag else "",
                    nacionalidade="",  # requer parse da tag <img title=...>
                    valor_mercado=valor_tag.get_text(strip=True) if valor_tag else "",
                    extraido_em=extraido_em,
                )
            )
        except AttributeError:
            continue

    logger.info(f"{len(jogadores)} jogadores extraídos do elenco.")
    return jogadores


def save_elenco(jogadores: list[JogadorElenco]) -> Path:
    today = datetime.now().strftime("%Y-%m-%d")
    out_dir = RAW_DATA_DIR / today
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "elenco_valor_mercado.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump([asdict(j) for j in jogadores], f, ensure_ascii=False, indent=2)
    logger.info(f"Salvo: {out_path}")
    return out_path


if __name__ == "__main__":
    elenco = scrape_elenco()
    if elenco:
        save_elenco(elenco)
