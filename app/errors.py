from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _mensagem(exc: RequestValidationError) -> str:
    erros = exc.errors()
    if not erros:
        return "Requisição inválida"
    primeiro = erros[0]
    campo = ".".join(str(p) for p in primeiro.get("loc", []) if p != "body")
    msg = primeiro.get("msg", "valor inválido")
    return f"{campo}: {msg}" if campo else msg


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"erro": _mensagem(exc)})
