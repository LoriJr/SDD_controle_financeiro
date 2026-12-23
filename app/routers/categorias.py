from fastapi import APIRouter, HTTPException, status

from app.models.categoria import Categoria, CategoriaEntrada
from app.repositories import categorias as repo

router = APIRouter(prefix="/categorias", tags=["categorias"])


@router.post("", response_model=Categoria, status_code=status.HTTP_201_CREATED)
def criar_categoria(payload: CategoriaEntrada) -> Categoria:
    try:
        return repo.criar(payload)
    except repo.NomeDuplicado:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="já existe uma categoria com esse nome",
        ) from None


@router.get("", response_model=list[Categoria])
def listar_categorias() -> list[Categoria]:
    return repo.listar()
