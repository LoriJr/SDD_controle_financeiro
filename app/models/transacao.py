from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PlainSerializer, field_validator

# Decimal internamente (2 casas); serializado como número no JSON.
Valor = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float)]

DUAS_CASAS = Decimal("0.01")


class TransacaoCriar(BaseModel):
    data: date
    descricao: str
    valor: Valor = Field(gt=0)
    tipo: Literal["entrada", "saida"]

    @field_validator("valor")
    @classmethod
    def arredondar(cls, v: Decimal) -> Decimal:
        return v.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


class Transacao(BaseModel):
    id: int
    data: date
    descricao: str
    valor: Valor
    tipo: Literal["entrada", "saida"]
