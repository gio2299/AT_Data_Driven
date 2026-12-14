"""Agente ReAct (LangChain) que consulta os dados da partida por meio de ferramentas."""
import pandas as pd
from langchain.agents import create_agent
from langchain_core.tools import tool

from app.core.events import montar_fatos_partida
from app.core.llm import LLMFalhaError, criar_llm
from app.core.players import (
    JogadorNaoEncontradoError,
    estatisticas_jogador,
    tabela_estatisticas,
)

INSTRUCAO_AGENTE = """Você é um analista de futebol que responde sobre UMA partida.
REGRAS:
- Responda em português do Brasil.
- Use SEMPRE as ferramentas para obter números. Nunca invente dados.
- Se a ferramenta não trouxer a informação, diga que não encontrou.
- "primeiro tempo" = periodo 1; "segundo tempo" = periodo 2; jogo todo = periodo 0.
- Para perguntas que envolvem dois jogadores, use comparar_jogadores.
- Nomes de times seguem o StatsBomb, em inglês (France, Croatia).
"""


def criar_ferramentas(eventos: pd.DataFrame) -> list:
    """Cria as ferramentas do agente, já ligadas aos dados de uma partida."""
    tabela = tabela_estatisticas(eventos)
    fatos = montar_fatos_partida(eventos)

    @tool
    def consultar_eventos(tipo: str = "todos", time: str = "") -> str:
        """Lista os eventos principais da partida.
        tipo: 'gol', 'cartao' ou 'todos'. time: nome do time em inglês (opcional)."""
        linhas = []
        if tipo in ("gol", "todos"):
            for g in fatos["gols"]:
                if time and g["time"] != time:
                    continue
                extra = f", assistência de {g['assistencia']}" if g["assistencia"] else ""
                linhas.append(f"{g['minuto']}' (tempo {g['periodo']}) GOL de {g['jogador']} "
                              f"({g['time']}, {g['tipo']}){extra}")
        if tipo in ("cartao", "todos"):
            for c in fatos["cartoes"]:
                if time and c["time"] != time:
                    continue
                linhas.append(f"{c['minuto']}' (tempo {c['periodo']}) CARTÃO {c['cartao']} "
                              f"para {c['jogador']} ({c['time']})")
        return "\n".join(linhas) or "Nenhum evento encontrado com esses filtros."

    @tool
    def ranking_jogadores(metrica: str, periodo: int = 0, limite: int = 3) -> str:
        """Ranking dos jogadores que mais fizeram algo.
        metrica: passes, finalizacoes, finalizacoes_no_alvo, gols, assistencias, desarmes
        ou interceptacoes. periodo: 0 = jogo todo, 1 = primeiro tempo, 2 = segundo tempo.
        Por tempo, só 'passes' e 'finalizacoes' estão disponíveis."""
        if periodo in (1, 2):
            tipos = {"passes": "Pass", "finalizacoes": "Shot"}
            if metrica not in tipos:
                return "Por tempo, só é possível ranquear passes e finalizacoes."
            sub = eventos[(eventos["period"] == periodo) & (eventos["type"] == tipos[metrica])]
            contagem = sub.groupby("player").size().sort_values(ascending=False).head(limite)
            return "\n".join(f"{jogador}: {n}" for jogador, n in contagem.items()) or "Sem dados."
        if metrica not in tabela.columns:
            return f"Métrica inválida: {metrica}."
        top = tabela.sort_values(metrica, ascending=False).head(limite)
        return "\n".join(f"{r['jogador']} ({r['time']}): {int(r[metrica])}" for _, r in top.iterrows())

    @tool
    def comparar_jogadores(jogador_a: str, jogador_b: str) -> str:
        """Compara as estatísticas de dois jogadores. Aceita nome ou parte do nome."""
        try:
            a = estatisticas_jogador(eventos, jogador_a)
            b = estatisticas_jogador(eventos, jogador_b)
        except JogadorNaoEncontradoError as erro:
            return str(erro)
        campos = ["minutos", "passes", "precisao_passes_pct", "finalizacoes",
                  "finalizacoes_no_alvo", "gols", "assistencias", "desarmes", "interceptacoes"]
        return "\n".join(f"{c}: {a['jogador']}={a[c]} | {b['jogador']}={b[c]}" for c in campos)

    return [consultar_eventos, ranking_jogadores, comparar_jogadores]


def criar_agente(eventos: pd.DataFrame):
    """Agente ReAct: o LLM decide quais ferramentas chamar até chegar na resposta."""
    return create_agent(model=criar_llm(0.0), tools=criar_ferramentas(eventos),
                        system_prompt=INSTRUCAO_AGENTE)


def perguntar(agente, pergunta: str) -> tuple[str, list[dict]]:
    """Faz uma pergunta ao agente. Devolve (resposta, ferramentas usadas)."""
    try:
        resultado = agente.invoke({"messages": [{"role": "user", "content": pergunta}]})
    except Exception as erro:
        raise LLMFalhaError(f"{type(erro).__name__}: {erro}") from erro
    passos = [{"ferramenta": c["name"], "argumentos": c["args"]}
              for m in resultado["messages"] for c in (getattr(m, "tool_calls", None) or [])]
    return resultado["messages"][-1].text.strip(), passos