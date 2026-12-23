from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.errors import register_error_handlers
from app.routers import categorias, dashboard, exportacao, resumo, transacoes


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Controle de Gastos Pessoais", lifespan=lifespan)
register_error_handlers(app)
app.include_router(transacoes.router)
app.include_router(categorias.router)
app.include_router(resumo.router)
app.include_router(exportacao.router)
app.include_router(dashboard.router)


@app.get("/health")
def health():
    return {"status": "ok"}
