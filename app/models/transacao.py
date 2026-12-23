import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, PlainSerializer, field_validator

# Decimal internamente (2 casas); serializado como número no JSON.
Valor = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float)]

DUAS_CASAS = Decimal("0.01")
TIPOS = ("entrada", "saida")
_DATA_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class TransacaoEntrada(BaseModel):
    """Dados de escrita (POST e PUT). Toda a validação do projeto fica aqui."""

    data: date
    descricao: str
    valor: Valor
    tipo: Literal["entrada", "saida"]
    categoria_id: int | None = None

    @field_validator("data", mode="before")
    @classmethod
    def validar_data(cls, v: Any) -> date:
        erro = "data deve estar no formato YYYY-MM-DD e ser uma data válida"
        if not isinstance(v, str) or not _DATA_ISO.match(v):
            raise ValueError(erro)
        try:
            return date.fromisoformat(v)
        except ValueError:
            raise ValueError(erro) from None

    @field_validator("descricao", mode="before")
    @classmethod
    def validar_descricao(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("descricao deve ser um texto")
        v = v.strip()
        if not v:
            raise ValueError("descricao não pode ser vazia")
        return v

    @field_validator("tipo", mode="before")
    @classmethod
    def validar_tipo(cls, v: Any) -> str:
        if v not in TIPOS:
            raise ValueError("tipo deve ser 'entrada' ou 'saida'")
        return v

    @field_validator("valor", mode="before")
    @classmethod
    def rejeitar_booleano(cls, v: Any) -> Any:
        if isinstance(v, bool):
            raise ValueError("valor deve ser um número")
        return v

    @field_validator("valor")
    @classmethod
    def validar_valor(cls, v: Decimal) -> Decimal:
        v = v.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)
        if v <= 0:
            raise ValueError("valor deve ser maior que zero")
        return v

    @field_validator("categoria_id", mode="before")
    @classmethod
    def validar_categoria_id(cls, v: Any) -> Any:
        if isinstance(v, bool):
            raise ValueError("categoria_id deve ser um número inteiro")
        return v


class Transacao(BaseModel):
    id: int
    data: date
    descricao: str
    valor: Valor
    tipo: Literal["entrada", "saida"]
    categoria_id: int | None = None
