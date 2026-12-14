"""Extração dos eventos principais de uma partida: gols, assistências, cartões e placar."""
import pandas as pd

PERIODOS_DE_JOGO = [1, 2, 3, 4]


def _valor(linha, coluna):
    """Lê uma coluna da linha; devolve None se a coluna não existir ou estiver vazia."""
    valor = linha.get(coluna)
    return None if pd.isna(valor) else valor


def listar_times(eventos: pd.DataFrame) -> list[str]:
    """Nomes dos dois times da partida."""
    return list(eventos["team"].dropna().unique())[:2]


def extrair_gols(eventos: pd.DataFrame) -> list[dict]:
    """Gols da partida (inclui gols contra), com autor, minuto e assistência."""
    jogo = eventos[eventos["period"].isin(PERIODOS_DE_JOGO)]
    times = listar_times(eventos)
    gols = []

    chutes = jogo[(jogo["type"] == "Shot") & (jogo["shot_outcome"] == "Goal")]
    for _, chute in chutes.iterrows():
        assistente = None
        id_passe = _valor(chute, "shot_key_pass_id")
        if id_passe is not None:
            passe = eventos[eventos["id"] == id_passe]
            if not passe.empty and _valor(passe.iloc[0], "pass_goal_assist"):
                assistente = passe.iloc[0]["player"]
        gols.append({
            "minuto": int(chute["minute"]),
            "periodo": int(chute["period"]),
            "time": chute["team"],
            "jogador": chute["player"],
            "assistencia": assistente,
            "tipo": "penalti" if _valor(chute, "shot_type") == "Penalty" else "normal",
        })

    contra = jogo[jogo["type"] == "Own Goal Against"]
    for _, evento in contra.iterrows():
        beneficiado = [t for t in times if t != evento["team"]][0]
        gols.append({
            "minuto": int(evento["minute"]),
            "periodo": int(evento["period"]),
            "time": beneficiado,
            "jogador": evento["player"],
            "assistencia": None,
            "tipo": "gol_contra",
        })

    return sorted(gols, key=lambda g: (g["periodo"], g["minuto"]))


def extrair_cartoes(eventos: pd.DataFrame) -> list[dict]:
    """Cartões amarelos e vermelhos (por falta ou por comportamento)."""
    cartoes = []
    for coluna in ("foul_committed_card", "bad_behaviour_card"):
        if coluna not in eventos.columns:
            continue
        for _, evento in eventos[eventos[coluna].notna()].iterrows():
            cartoes.append({
                "minuto": int(evento["minute"]),
                "periodo": int(evento["period"]),
                "time": evento["team"],
                "jogador": evento["player"],
                "cartao": evento[coluna],
            })
    return sorted(cartoes, key=lambda c: (c["periodo"], c["minuto"]))


def calcular_placar(gols: list[dict], times: list[str]) -> dict[str, int]:
    """Conta quantos gols cada time fez."""
    return {time: sum(1 for g in gols if g["time"] == time) for time in times}



def estatisticas_times(eventos: pd.DataFrame) -> dict[str, dict]:
    """Passes, chutes e xG de cada time."""
    jogo = eventos[eventos["period"].isin(PERIODOS_DE_JOGO)]
    resultado = {}
    for time in listar_times(eventos):
        do_time = jogo[jogo["team"] == time]
        passes = do_time[do_time["type"] == "Pass"]
        chutes = do_time[do_time["type"] == "Shot"]
        passes_certos = int(passes["pass_outcome"].isna().sum())
        resultado[time] = {
            "passes": len(passes),
            "precisao_passes_pct": round(100 * passes_certos / len(passes), 1) if len(passes) else 0.0,
            "chutes": len(chutes),
            "chutes_no_alvo": int(chutes["shot_outcome"].isin(["Goal", "Saved", "Saved to Post"]).sum()),
            "xG": round(float(chutes["shot_statsbomb_xg"].sum()), 2),
        }
    return resultado


def montar_fatos_partida(eventos: pd.DataFrame) -> dict:
    """Reúne os fatos da partida em um único dicionário (é isso que o LLM vai receber)."""
    times = listar_times(eventos)
    gols = extrair_gols(eventos)
    return {
        "times": times,
        "placar": calcular_placar(gols, times),
        "gols": gols,
        "cartoes": extrair_cartoes(eventos),
        "estatisticas_times": estatisticas_times(eventos),
    }