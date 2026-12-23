import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, PlainSerializer, ValidationInfo, field_validator, model_validator

# Decimal internamente (2 casas); serializado como número no JSON.
Valor = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float)]

DUAS_CASAS = Decimal("0.01")
VALOR_MAXIMO = Decimal("999999999.99")
TIPOS = ("entrada", "saida")
_DATA_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def ler_data(v: Any, campo: str) -> date:
    """Lê uma data exatamente YYYY-MM-DD; `campo` é citado na mensagem de erro."""
    erro = f"{campo} deve estar no formato YYYY-MM-DD e ser uma data válida"
    if not isinstance(v, str) or not _DATA_ISO.match(v):
        raise ValueError(erro)
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValueError(erro) from None


def ler_texto(v: Any, campo: str) -> str:
    """Lê um texto sem espaços nas pontas; recusa o que o SQLite não consegue gravar em UTF-8."""
    if not isinstance(v, str):
        raise ValueError(f"{campo} deve ser um texto")
    try:
        v.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{campo} contém caracteres inválidos") from None
    return v.strip()


class TransacaoEntrada(BaseModel):
    """Dados de escrita (POST e PUT), com as regras de validação."""

    data: date
    descricao: str
    valor: Valor
    tipo: Literal["entrada", "saida"]
    categoria_id: int | None = None

    @field_validator("data", mode="before")
    @classmethod
    def validar_data(cls, v: Any) -> date:
        return ler_data(v, "data")

    @field_validator("descricao", mode="before")
    @classmethod
    def validar_descricao(cls, v: Any) -> str:
        v = ler_texto(v, "descricao")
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
    def rejeitar_nao_numerico(cls, v: Any) -> Any:
        # Decimal aceita "1_0" como 10.
        if isinstance(v, bool) or (isinstance(v, str) and "_" in v):
            raise ValueError("valor deve ser um número")
        return v

    @field_validator("valor")
    @classmethod
    def validar_valor(cls, v: Decimal) -> Decimal:
        # Limites antes do quantize, que falha com números enormes.
        if v > VALOR_MAXIMO:
            raise ValueError(f"valor deve ser no máximo {VALOR_MAXIMO}")
        if v > 0:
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


class TransacaoExportada(Transacao):
    categoria: str | None = None  # nome da categoria


class FiltrosTransacao(BaseModel):
    """Parâmetros de GET /transacoes e GET /export.csv: opcionais, limites inclusivos; vazio equivale a ausente."""

    categoria: str | None = None
    data_inicio: date | None = None
    data_fim: date | None = None
    valor_min: Decimal | None = None
    valor_max: Decimal | None = None

    @field_validator("categoria")
    @classmethod
    def limpar_categoria(cls, v: str | None) -> str | None:
        return (v.strip() or None) if v else None

    @field_validator("data_inicio", "data_fim", mode="before")
    @classmethod
    def validar_datas(cls, v: Any, info: ValidationInfo) -> date | None:
        return None if v in (None, "") else ler_data(v, info.field_name)

    @field_validator("valor_min", "valor_max", mode="before")
    @classmethod
    def validar_valores(cls, v: Any, info: ValidationInfo) -> Decimal | None:
        if v in (None, ""):
            return None
        try:
            valor = None if "_" in v else Decimal(v)  # Decimal aceita "1_0" como 10
        except InvalidOperation:
            valor = None
        if valor is None or not valor.is_finite():
            raise ValueError(f"{info.field_name} deve ser um número")
        if valor < 0:
            raise ValueError(f"{info.field_name} não pode ser negativo")
        return valor

    @model_validator(mode="after")
    def validar_intervalos(self) -> Self:
        erros = []
        if self.data_inicio and self.data_fim and self.data_inicio > self.data_fim:
            erros.append("data_inicio não pode ser maior que data_fim")
        if (
            self.valor_min is not None
            and self.valor_max is not None
            and self.valor_min > self.valor_max
        ):
            erros.append("valor_min não pode ser maior que valor_max")
        if erros:
            raise ValueError("; ".join(erros))
        return self
