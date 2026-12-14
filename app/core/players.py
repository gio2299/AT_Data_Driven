"""Estatísticas dos jogadores."""
import unicodedata

import pandas as pd

PERIODOS_DE_JOGO = [1, 2, 3, 4]
CHUTES_NO_ALVO = ["Goal", "Saved", "Saved to Post"]


class JogadorNaoEncontradoError(Exception):
    """Jogador não encontrado na partida."""


def _sem_acentos(texto: str) -> str:
    """Remove acentos e maiúsculas."""
    base = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in base if not unicodedata.combining(c)).lower()


def listar_jogadores(eventos: pd.DataFrame) -> list[str]:
    """Lista os jogadores da partida."""
    return sorted(eventos["player"].dropna().unique())


def buscar_jogador(eventos: pd.DataFrame, nome: str) -> str:
    """Acha o nome oficial a partir de um trecho."""
    procurado = _sem_acentos(nome.strip())
    candidatos = [j for j in listar_jogadores(eventos) if procurado in _sem_acentos(j)]
    if not candidatos:
        raise JogadorNaoEncontradoError(f"Jogador '{nome}' não encontrado nesta partida.")
    return candidatos[0]


def minutos_jogados(eventos: pd.DataFrame) -> dict[str, int]:
    """Calcula os minutos de cada jogador."""
    jogo = eventos[eventos["period"].isin(PERIODOS_DE_JOGO)]
    fim = int(jogo["minute"].max())
    entrada, saida = {}, {}

    # titulares
    for _, linha in eventos[eventos["type"] == "Starting XI"].iterrows():
        for item in linha["tactics"]["lineup"]:
            entrada[item["player"]["name"]] = 0

    # substituições
    if "substitution_replacement" in eventos.columns:
        for _, linha in eventos[eventos["type"] == "Substitution"].iterrows():
            saida[linha["player"]] = int(linha["minute"])
            entrada[linha["substitution_replacement"]] = int(linha["minute"])

    # expulsões
    for coluna in ("foul_committed_card", "bad_behaviour_card"):
        if coluna in eventos.columns:
            expulsoes = eventos[eventos[coluna].isin(["Red Card", "Second Yellow"])]
            for _, linha in expulsoes.iterrows():
                saida.setdefault(linha["player"], int(linha["minute"]))

    return {nome: saida.get(nome, fim) - inicio for nome, inicio in entrada.items()}


def estatisticas_jogador(eventos: pd.DataFrame, nome: str) -> dict:
    """Perfil estatístico de um jogador."""
    oficial = buscar_jogador(eventos, nome)
    jogo = eventos[eventos["period"].isin(PERIODOS_DE_JOGO)]
    meus = jogo[jogo["player"] == oficial]

    # passes (sem resultado = passe certo)
    passes = meus[meus["type"] == "Pass"]
    passes_certos = int(passes["pass_outcome"].isna().sum())

    # finalizações
    chutes = meus[meus["type"] == "Shot"]
    desarmes = meus[(meus["type"] == "Duel") & (meus["duel_type"] == "Tackle")]
    time = meus["team"].iloc[0] if not meus.empty else None

    return {
        "jogador": oficial,
        "time": time,
        "minutos": minutos_jogados(eventos).get(oficial, 0),
        "passes": len(passes),
        "passes_certos": passes_certos,
        "precisao_passes_pct": round(100 * passes_certos / len(passes), 1) if len(passes) else 0.0,
        "finalizacoes": len(chutes),
        "finalizacoes_no_alvo": int(chutes["shot_outcome"].isin(CHUTES_NO_ALVO).sum()),
        "gols": int((chutes["shot_outcome"] == "Goal").sum()),
        "assistencias": int(passes["pass_goal_assist"].fillna(False).astype(bool).sum())
        if "pass_goal_assist" in passes.columns else 0,
        "desarmes": len(desarmes),
        "interceptacoes": int((meus["type"] == "Interception").sum()),
    }


def tabela_estatisticas(eventos: pd.DataFrame) -> pd.DataFrame:
    """Tabela com uma linha por jogador."""
    atuaram = minutos_jogados(eventos).keys()
    linhas = [estatisticas_jogador(eventos, nome) for nome in sorted(atuaram)]
    return pd.DataFrame(linhas)