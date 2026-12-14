"""Integração com o LLM (Gemini): criação do modelo e geração de texto."""
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app import config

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