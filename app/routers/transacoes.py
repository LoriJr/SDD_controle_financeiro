from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.models.transacao import FiltrosTransacao, Transacao, TransacaoEntrada
from app.repositories import categorias as repo_categorias
from app.repositories import transacoes as repo

router = APIRouter(prefix="/transacoes", tags=["transacoes"])

NAO_ENCONTRADA = "Transação não encontrada"


def _checar_categoria(payload: TransacaoEntrada) -> None:
    if payload.categoria_id is not None and not repo_categorias.existe(payload.categoria_id):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="categoria_id não existe",
        )


@router.post("", response_model=Transacao, status_code=status.HTTP_201_CREATED)
def criar_transacao(payload: TransacaoEntrada) -> Transacao:
    _checar_categoria(payload)
    return repo.criar(payload)


@router.get("", response_model=list[Transacao])
def listar_transacoes(filtros: Annotated[FiltrosTransacao, Query()]) -> list[Transacao]:
    return repo.listar(filtros)


@router.put("/{id}", response_model=Transacao)
def atualizar_transacao(id: int, payload: TransacaoEntrada) -> Transacao:
    _checar_categoria(payload)
    transacao = repo.atualizar(id, payload)
    if transacao is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NAO_ENCONTRADA)
    return transacao


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_transacao(id: int) -> Response:
    if not repo.excluir(id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NAO_ENCONTRADA)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
