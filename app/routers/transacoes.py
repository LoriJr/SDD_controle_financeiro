from fastapi import APIRouter, status

from app.models.transacao import Transacao, TransacaoCriar
from app.repositories import transacoes as repo

router = APIRouter(prefix="/transacoes", tags=["transacoes"])


@router.post("", response_model=Transacao, status_code=status.HTTP_201_CREATED)
def criar_transacao(payload: TransacaoCriar) -> Transacao:
    return repo.criar(payload)


@router.get("", response_model=list[Transacao])
def listar_transacoes() -> list[Transacao]:
    return repo.listar()
