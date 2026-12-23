import re
from datetime import date
from typing import Annotated

from pydantic import AfterValidator, BaseModel

from app.models.transacao import Valor

_MES_ISO = re.compile(r"[0-9]{4}-[0-9]{2}")


def _validar_mes(v: str) -> str:
    erro = "mes deve estar no formato YYYY-MM e ser um mês válido"
    if not _MES_ISO.fullmatch(v):
        raise ValueError(erro)
    try:
        date.fromisoformat(f"{v}-01")
    except ValueError:
        raise ValueError(erro) from None
    return v


Mes = Annotated[str, AfterValidator(_validar_mes)]


class Saldo(BaseModel):
    entradas: Valor
    saidas: Valor
    saldo: Valor


class TotalCategoria(BaseModel):
    categoria: str
    total: Valor


class Resumo(BaseModel):
    mes: str
    entradas: Valor
    saidas: Valor
    saldo: Valor
    por_categoria: list[TotalCategoria]
