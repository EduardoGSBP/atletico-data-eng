"""
Cliente para a API-Football (https://www.api-football.com/).

Por que API-Football e não uma API só-BR?
- Free tier generoso (100 req/dia) e estável
- Cobre Brasileirão, Libertadores, Copa do Brasil, Mundial de Clubes
- Dados granulares: eventos por partida, lineups, estatísticas de jogadores,
  cotações/odds, transferências

Time do Atlético Mineiro na API-Football: team_id = 1062
(o id é fixo, mas confirme rodando get_team_id() na primeira execução,
 caso a API mude o mapeamento)

Documentação: https://www.api-football.com/documentation-v3
"""

import os
import json
import time
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

BASE_URL = "https://v3.football.api-sports.io"
API_KEY = os.getenv("API_FOOTBALL_KEY")

RAW_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

ATLETICO_MG_TEAM_ID = 1062
BRASILEIRAO_LEAGUE_ID = 71
LIBERTADORES_LEAGUE_ID = 13
COPA_DO_BRASIL_LEAGUE_ID = 73

# O plano gratuito da API-Football só dá acesso a um conjunto limitado de
# temporadas passadas (na prática, geralmente as últimas 2-3 completas).
# Se seu plano der erro de "Free plans do not have access to this season",
# ajuste este valor — veja o erro exato no payload salvo em data/raw/.
DEFAULT_SEASON = 2023


class ApiFootballClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or API_KEY
        if not self.api_key:
            raise ValueError(
                "API_FOOTBALL_KEY não encontrada. Defina no arquivo .env "
                "(veja .env.example)."
            )
        self.headers = {
            "x-apisports-key": self.api_key,
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def _get(self, endpoint: str, params: dict, retries: int = 3) -> dict:
        """Faz GET com retry simples e respeito ao rate limit."""
        url = f"{BASE_URL}/{endpoint}"
        for attempt in range(1, retries + 1):
            resp = self.session.get(url, params=params, timeout=30)

            if resp.status_code == 429:
                logger.warning("Rate limit atingido, aguardando 60s...")
                time.sleep(60)
                continue

            resp.raise_for_status()
            data = resp.json()

            if data.get("errors"):
                logger.error(f"Erro da API: {data['errors']}")

            remaining = resp.headers.get("x-ratelimit-requests-remaining")
            if remaining is not None:
                logger.info(f"Requests restantes hoje: {remaining}")

            return data

        raise RuntimeError(f"Falha após {retries} tentativas em {endpoint}")

    def get_team_info(self, team_id: int = ATLETICO_MG_TEAM_ID) -> dict:
        return self._get("teams", {"id": team_id})

    def get_fixtures(
        self,
        team_id: int = ATLETICO_MG_TEAM_ID,
        season: int = None,
        league_id: Optional[int] = None,
    ) -> dict:
        """Busca partidas (passadas e futuras) de uma temporada."""
        season = season or DEFAULT_SEASON
        params = {"team": team_id, "season": season}
        if league_id:
            params["league"] = league_id
        return self._get("fixtures", params)

    def get_fixture_statistics(self, fixture_id: int) -> dict:
        """Estatísticas detalhadas de uma partida (posse, chutes, xG etc)."""
        return self._get("fixtures/statistics", {"fixture": fixture_id})

    def get_fixture_events(self, fixture_id: int) -> dict:
        """Eventos da partida: gols, cartões, substituições."""
        return self._get("fixtures/events", {"fixture": fixture_id})

    def get_fixture_lineups(self, fixture_id: int) -> dict:
        return self._get("fixtures/lineups", {"fixture": fixture_id})

    def get_squad(self, team_id: int = ATLETICO_MG_TEAM_ID) -> dict:
        """Elenco atual com posição, idade, número da camisa."""
        return self._get("players/squads", {"team": team_id})

    def get_player_statistics(self, player_id: int, season: int = None) -> dict:
        season = season or DEFAULT_SEASON
        return self._get("players", {"id": player_id, "season": season})

    def get_standings(self, league_id: int = BRASILEIRAO_LEAGUE_ID, season: int = None) -> dict:
        season = season or DEFAULT_SEASON
        return self._get("standings", {"league": league_id, "season": season})

    def get_transfers(self, team_id: int = ATLETICO_MG_TEAM_ID) -> dict:
        return self._get("transfers", {"team": team_id})


def save_raw(data: dict, name: str) -> Path:
    """Salva a resposta bruta em JSON, particionado por data de extração
    (padrão de data lake: camada bronze / raw)."""
    today = datetime.now().strftime("%Y-%m-%d")
    out_dir = RAW_DATA_DIR / today
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"Salvo: {out_path}")
    return out_path


def run_full_extraction(season: Optional[int] = None):
    """Roda a extração completa do dia: partidas, elenco, tabela, transferências.
    Pensado para ser chamado pela DAG do Airflow.
    """
    client = ApiFootballClient()
    season = season or DEFAULT_SEASON

    save_raw(client.get_fixtures(season=season), "fixtures")
    save_raw(client.get_squad(), "squad")
    save_raw(client.get_standings(season=season), "standings_brasileirao")
    save_raw(client.get_transfers(), "transfers")

    logger.info("Extração completa finalizada.")


if __name__ == "__main__":
    run_full_extraction()
