"""Acesso aos dados abertos do StatsBomb."""
import warnings
from functools import lru_cache

from statsbombpy import sb

warnings.filterwarnings("ignore", message=".*credentials.*")  # silencia o aviso de dados abertos


class DataSourceError(Exception):
    """Falha ao buscar dados da partida (ID inexistente, sem internet...)."""


@lru_cache(maxsize=8)  # guarda partidas já baixadas, pra não baixar de novo
def get_raw_match_data(match_id: int) -> dict:
    """Recebe o ID de uma partida e devolve os dados brutos: eventos e escalações."""
    try:
        events = sb.events(match_id=match_id)
        lineups = sb.lineups(match_id=match_id)
    except Exception as exc:
        raise DataSourceError(f"Não foi possível carregar a partida {match_id}: {exc}") from exc
    if events is None or events.empty:
        raise DataSourceError(f"Partida {match_id} sem eventos.")
    return {"events": events, "lineups": lineups}