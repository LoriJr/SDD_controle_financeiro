from fastapi import APIRouter, HTTPException, Response, status

from app.models.transacao import Transacao, TransacaoEntrada
from app.repositories import transacoes as repo

router = APIRouter(prefix="/transacoes", tags=["transacoes"])

NAO_ENCONTRADA = "Transação não encontrada"


@router.post("", response_model=Transacao, status_code=status.HTTP_201_CREATED)
def criar_transacao(payload: TransacaoEntrada) -> Transacao:
    return repo.criar(payload)


@router.get("", response_model=list[Transacao])
def listar_transacoes() -> list[Transacao]:
    return repo.listar()


@router.put("/{id}", response_model=Transacao)
def atualizar_transacao(id: int, payload: TransacaoEntrada) -> Transacao:
    transacao = repo.atualizar(id, payload)
    if transacao is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NAO_ENCONTRADA)
    return transacao


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_transacao(id: int) -> Response:
    if not repo.excluir(id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NAO_ENCONTRADA)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
