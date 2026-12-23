from typing import Any

from pydantic import BaseModel, field_validator

from app.models.transacao import ler_texto


def chave_nome(nome: str) -> str:
    """Forma normalizada do nome, usada para unicidade e busca (ignora maiúsculas)."""
    return nome.strip().casefold()


class CategoriaEntrada(BaseModel):
    nome: str

    @field_validator("nome", mode="before")
    @classmethod
    def validar_nome(cls, v: Any) -> str:
        v = ler_texto(v, "nome")
        if not v:
            raise ValueError("nome não pode ser vazio")
        return v


class Categoria(BaseModel):
    id: int
    nome: str
