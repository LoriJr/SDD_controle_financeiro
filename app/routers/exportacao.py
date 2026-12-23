from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.exportacao import gerar_csv
from app.models.transacao import FiltrosTransacao
from app.repositories import transacoes as repo

router = APIRouter(tags=["exportacao"])


class RespostaCSV(Response):
    media_type = "text/csv"


@router.get("/export.csv", response_class=RespostaCSV)
def exportar_csv(filtros: Annotated[FiltrosTransacao, Query()]) -> RespostaCSV:
    conteudo = gerar_csv(repo.listar_para_exportar(filtros))
    return RespostaCSV(
        content=conteudo.encode("utf-8-sig"),  # BOM: o Excel reconhece os acentos
        headers={"Content-Disposition": 'attachment; filename="export.csv"'},
    )
