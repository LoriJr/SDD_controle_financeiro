from fastapi import APIRouter

from app.models.resumo import Mes, Resumo, Saldo
from app.repositories import resumo as repo

router = APIRouter(tags=["resumo"])


@router.get("/saldo", response_model=Saldo)
def obter_saldo() -> Saldo:
    return repo.saldo()


@router.get("/resumo", response_model=Resumo)
def obter_resumo(mes: Mes) -> Resumo:
    return repo.resumo(mes)
