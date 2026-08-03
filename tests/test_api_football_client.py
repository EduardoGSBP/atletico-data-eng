"""
Testes unitários do cliente da API-Football.
Usam mocks — não fazem chamadas reais à API (não gastam sua cota).

Rodar com: pytest tests/
"""

import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

sys.path.append(str(Path(__file__).resolve().parent.parent / "ingestion"))

from api_football_client import ApiFootballClient, ATLETICO_MG_TEAM_ID  # noqa: E402


@pytest.fixture
def client():
    return ApiFootballClient(api_key="fake-key-for-tests")


def test_client_requires_api_key():
    with patch("api_football_client.API_KEY", None):
        with pytest.raises(ValueError):
            ApiFootballClient(api_key=None)


@patch("api_football_client.requests.Session.get")
def test_get_fixtures_calls_correct_endpoint(mock_get, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"response": [], "errors": []}
    mock_response.headers = {}
    mock_get.return_value = mock_response

    client.get_fixtures(team_id=ATLETICO_MG_TEAM_ID, season=2026)

    called_url = mock_get.call_args[0][0]
    called_params = mock_get.call_args[1]["params"]

    assert "fixtures" in called_url
    assert called_params["team"] == ATLETICO_MG_TEAM_ID
    assert called_params["season"] == 2026


@patch("api_football_client.requests.Session.get")
@patch("api_football_client.time.sleep", return_value=None)
def test_handles_rate_limit_with_retry(mock_sleep, mock_get, client):
    rate_limited = MagicMock(status_code=429)
    success = MagicMock(status_code=200)
    success.json.return_value = {"response": [], "errors": []}
    success.headers = {}
    mock_get.side_effect = [rate_limited, success]

    result = client.get_squad()

    assert result == {"response": [], "errors": []}
    assert mock_get.call_count == 2
