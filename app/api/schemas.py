"""Modelos Pydantic: validam as entradas e as saídas da API."""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


# Entrada
class PartidaEntrada(BaseModel):
    match_id: int = Field(..., gt=0, description="ID da partida no StatsBomb Open Data", examples=[8658])


class PerfilEntrada(PartidaEntrada):
    player_name: str = Field(
        ..., min_length=2, max_length=100, examples=["Griezmann"],
        description="Nome ou parte do nome do jogador (aceita sem acento)",
    )
    include_analysis: bool = Field(False, description="Se true, inclui uma análise escrita pelo LLM")

    @field_validator("player_name")
    @classmethod
    def limpar_nome(cls, valor: str) -> str:
        valor = valor.strip()
        if len(valor) < 2:
            raise ValueError("player_name deve ter ao menos 2 caracteres")
        return valor


class NarracaoEntrada(PartidaEntrada):
    style: Literal["formal", "humoristico", "tecnico"] = Field("formal", description="Estilo da narração")


# Saída
class Gol(BaseModel):
    minuto: int
    periodo: int
    time: str
    jogador: str
    assistencia: Optional[str] = None
    tipo: Literal["normal", "penalti", "gol_contra"]


class Cartao(BaseModel):
    minuto: int
    periodo: int
    time: str
    jogador: str
    cartao: str


class ResumoResposta(BaseModel):
    match_id: int
    times: list[str]
    placar: dict[str, int]
    gols: list[Gol]
    cartoes: list[Cartao]
    resumo: str


class EstatisticasJogador(BaseModel):
    jogador: str
    time: Optional[str] = None
    minutos: int = Field(ge=0)
    passes: int = Field(ge=0)
    passes_certos: int = Field(ge=0)
    precisao_passes_pct: float = Field(ge=0, le=100)
    finalizacoes: int = Field(ge=0)
    finalizacoes_no_alvo: int = Field(ge=0)
    gols: int = Field(ge=0)
    assistencias: int = Field(ge=0)
    desarmes: int = Field(ge=0)
    interceptacoes: int = Field(ge=0)


class PerfilResposta(BaseModel):
    match_id: int
    estatisticas: EstatisticasJogador
    analise: Optional[str] = None


class NarracaoResposta(BaseModel):
    match_id: int
    style: Literal["formal", "humoristico", "tecnico"]
    narracao: str


class ErroResposta(BaseModel):
    detail: str