"""API FastAPI: resumo, perfil de jogador e narração de partidas de futebol."""
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.core.data import DataSourceError, get_raw_match_data
from app.core.events import montar_fatos_partida
from app.core.llm import (
    LLMFalhaError,
    LLMNaoConfiguradoError,
    analisar_jogador,
    narrar_partida,
    resumir_partida,
)
from app.core.players import JogadorNaoEncontradoError, estatisticas_jogador

from .schemas import (
    ErroResposta,
    NarracaoEntrada,
    NarracaoResposta,
    PartidaEntrada,
    PerfilEntrada,
    PerfilResposta,
    ResumoResposta,
)

DESCRICAO = """
API de análise de **uma partida de futebol** (dados abertos do StatsBomb) com apoio de LLM.

* `POST /match_summary` - resumo da partida
* `POST /player_profile` - perfil estatístico de um jogador
* `POST /narration` - narração personalizada (formal, humoristico, tecnico)

Partida de exemplo: **8658** (final da Copa de 2018, França 4x2 Croácia).
"""

app = FastAPI(title="API de Análise de Partidas de Futebol", version="1.0.0", description=DESCRICAO)

ERROS = {
    404: {"model": ErroResposta, "description": "Jogador não encontrado"},
    502: {"model": ErroResposta, "description": "Falha nos dados ou no LLM"},
    503: {"model": ErroResposta, "description": "LLM não configurado"},
}


# Tratamento de erros
@app.exception_handler(JogadorNaoEncontradoError)
async def erro_jogador(_, erro: JogadorNaoEncontradoError):
    return JSONResponse(status_code=404, content={"detail": str(erro)})


@app.exception_handler(DataSourceError)
async def erro_dados(_, erro: DataSourceError):
    return JSONResponse(status_code=502, content={"detail": str(erro)})


@app.exception_handler(LLMNaoConfiguradoError)
async def erro_llm_config(_, erro: LLMNaoConfiguradoError):
    return JSONResponse(status_code=503, content={"detail": str(erro)})


@app.exception_handler(LLMFalhaError)
async def erro_llm_falha(_, erro: LLMFalhaError):
    return JSONResponse(status_code=502, content={"detail": f"Falha no LLM: {erro}"})


# Endpoints
@app.get("/health", tags=["infra"], summary="Verifica se a API está no ar")
def health():
    return {"status": "ok"}


@app.post("/match_summary", response_model=ResumoResposta, responses=ERROS, tags=["partida"],
          summary="Resumo da partida")
def match_summary(entrada: PartidaEntrada):
    eventos = get_raw_match_data(entrada.match_id)["events"]
    fatos = montar_fatos_partida(eventos)
    return {
        "match_id": entrada.match_id,
        "times": fatos["times"],
        "placar": fatos["placar"],
        "gols": fatos["gols"],
        "cartoes": fatos["cartoes"],
        "resumo": resumir_partida(fatos),
    }


@app.post("/player_profile", response_model=PerfilResposta, responses=ERROS, tags=["jogador"],
          summary="Perfil detalhado de um jogador")
def player_profile(entrada: PerfilEntrada):
    eventos = get_raw_match_data(entrada.match_id)["events"]
    estatisticas = estatisticas_jogador(eventos, entrada.player_name)
    analise = analisar_jogador(estatisticas) if entrada.include_analysis else None
    return {"match_id": entrada.match_id, "estatisticas": estatisticas, "analise": analise}


@app.post("/narration", response_model=NarracaoResposta, responses=ERROS, tags=["partida"],
          summary="Narração personalizada (formal, humoristico ou tecnico)")
def narration(entrada: NarracaoEntrada):
    eventos = get_raw_match_data(entrada.match_id)["events"]
    fatos = montar_fatos_partida(eventos)
    return {"match_id": entrada.match_id, "style": entrada.style,
            "narracao": narrar_partida(fatos, entrada.style)}