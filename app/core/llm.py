"""Integração com o LLM (Gemini): modelo, prompts e geração de texto."""
import json
import logging
import warnings

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app import config

warnings.filterwarnings("ignore", message=".*fixed sampling defaults.*")

log = logging.getLogger(__name__)


class LLMNaoConfiguradoError(Exception):
    """Falta a chave de API ou o nome do modelo no .env."""


class LLMFalhaError(Exception):
    """O LLM foi chamado, mas falhou (timeout, limite de uso, erro de rede...)."""


def criar_llm(temperatura: float = 0.3) -> ChatGoogleGenerativeAI:
    """Cria o cliente do Gemini com as configurações do .env."""
    if not config.chave_api():
        raise LLMNaoConfiguradoError("GOOGLE_API_KEY não encontrada no arquivo .env.")
    if not config.modelo():
        raise LLMNaoConfiguradoError("LLM_MODEL não encontrado no arquivo .env.")
    return ChatGoogleGenerativeAI(
        model=config.modelo(),
        google_api_key=config.chave_api(),
        temperature=temperatura,
        timeout=config.timeout(),
        max_retries=config.tentativas(),
    )


def gerar_texto(instrucao: str, conteudo: str, temperatura: float = 0.3) -> str:
    """Envia uma instrução (system) e um conteúdo (user) ao LLM e devolve o texto."""
    llm = criar_llm(temperatura)
    try:
        resposta = llm.invoke([SystemMessage(content=instrucao), HumanMessage(content=conteudo)])
    except Exception as erro:
        log.warning("Falha na chamada ao LLM: %s", erro)
        raise LLMFalhaError(f"{type(erro).__name__}: {erro}") from erro

    texto = resposta.text.strip()
    if not texto:
        raise LLMFalhaError("O modelo devolveu uma resposta vazia.")
    return texto


# ---------------------------------------------------------------------------
# PROMPTS
# Técnicas: papel , regras explícitas, "use somente os fatos" (evita
# invenção), exemplo da saída esperada e estilos parametrizados.
# ---------------------------------------------------------------------------
REGRAS_COMUNS = """- Use SOMENTE os fatos do JSON. Nunca invente jogadores, minutos, placares ou estatísticas.
- Escreva em português do Brasil e traduza o nome das seleções (France = França).
- Em gols do tipo gol_contra, 'time' é o time beneficiado e 'jogador' é quem marcou contra.
- Se um dado não estiver no JSON, não o mencione."""

INSTRUCAO_RESUMO = f"""Você é um jornalista esportivo brasileiro que resume partidas de futebol.
REGRAS:
{REGRAS_COMUNS}
- Escreva um parágrafo de 3 a 5 frases, com tom claro e amigável.
- Comece pelo resultado e depois cite os destaques: autores dos gols, assistências e cartões.
EXEMPLO DE SAÍDA:
"O time A venceu o time B por 3 a 1. Os destaques foram os gols de João e Lucas, além de uma assistência de Ana."
"""

ESTILOS_NARRACAO = {
    "formal": (
        "Estilo FORMAL: linguagem técnica, objetiva e impessoal, como um relatório de imprensa. "
        "Frases curtas, sem gírias e sem exclamações. Ordem cronológica. 2 a 3 parágrafos."
    ),
    "humoristico": (
        "Estilo HUMORÍSTICO: narrador de rádio descontraído e criativo, com bom humor, metáforas, "
        "trocadilhos leves e exclamações. Pode brincar com as situações, sem ofender jogadores. "
        "Os fatos continuam corretos. 2 a 3 parágrafos."
    ),
    "tecnico": (
        "Estilo TÉCNICO: análise detalhada de comentarista tático. Relacione os eventos com as "
        "estatísticas dos times (xG, chutes, precisão de passes) e explique o que os números "
        "sugerem sobre o jogo. 3 a 4 parágrafos."
    ),
}

INSTRUCAO_NARRACAO = f"""Você é um narrador esportivo brasileiro. Crie uma narrativa da partida a partir dos fatos em JSON.
REGRAS:
{REGRAS_COMUNS}
- Cite os minutos dos lances quando disponíveis.
- {{estilo}}
"""

INSTRUCAO_JOGADOR = f"""Você é um analista de desempenho de futebol.
REGRAS:
{REGRAS_COMUNS}
- Escreva de 3 a 4 frases sobre o desempenho do jogador nesta partida, usando as estatísticas do JSON.
- Destaque pontos fortes e pontos de atenção (precisão de passes, finalizações no alvo, desarmes).
"""


def _json(dados) -> str:
    return json.dumps(dados, ensure_ascii=False, default=str, indent=1)


def resumir_partida(fatos: dict) -> str:
    """Resumo da partida (fatos vindos de montar_fatos_partida)."""
    return gerar_texto(INSTRUCAO_RESUMO, f"Fatos da partida (JSON):\n{_json(fatos)}", 0.3)


def narrar_partida(fatos: dict, estilo: str) -> str:
    """Narração da partida em um dos estilos: formal, humoristico ou tecnico."""
    if estilo not in ESTILOS_NARRACAO:
        raise ValueError(f"Estilo inválido: '{estilo}'. Use um de {list(ESTILOS_NARRACAO)}.")
    instrucao = INSTRUCAO_NARRACAO.format(estilo=ESTILOS_NARRACAO[estilo])
    return gerar_texto(instrucao, f"Fatos da partida (JSON):\n{_json(fatos)}", 0.5)


def analisar_jogador(estatisticas: dict) -> str:
    """Análise textual do desempenho de um jogador."""
    return gerar_texto(INSTRUCAO_JOGADOR, f"Estatísticas do jogador (JSON):\n{_json(estatisticas)}", 0.3)