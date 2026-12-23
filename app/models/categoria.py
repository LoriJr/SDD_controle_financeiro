from typing import Any

from pydantic import BaseModel, field_validator


def chave_nome(nome: str) -> str:
    """Forma normalizada do nome, usada para unicidade e busca (ignora maiúsculas)."""
    return nome.strip().casefold()


class CategoriaEntrada(BaseModel):
    nome: str

    @field_validator("nome", mode="before")
    @classmethod
    def validar_nome(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("nome deve ser um texto")
        v = v.strip()
        if not v:
            raise ValueError("nome não pode ser vazio")
        return v


class Categoria(BaseModel):
    id: int
    nome: str
