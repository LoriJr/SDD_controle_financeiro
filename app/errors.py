from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

_PREFIXO_VALUE_ERROR = "Value error, "

# Mensagens padrão do FastAPI/Starlette.
_HTTP_TRADUZIDO = {
    "Not Found": "rota não encontrada",
    "Method Not Allowed": "método não permitido",
    "There was an error parsing the body": "não foi possível ler o corpo da requisição",
}


def _traduzir(erro: dict) -> str:
    loc = [str(p) for p in erro.get("loc", ()) if p not in ("body", "path", "query")]
    campo = ".".join(loc)
    tipo = erro.get("type", "")
    msg = erro.get("msg", "valor inválido")

    if tipo == "value_error":
        return msg.removeprefix(_PREFIXO_VALUE_ERROR)
    if tipo == "missing":
        return f"{campo} é obrigatório" if campo else "corpo da requisição é obrigatório"
    if tipo == "json_invalid":
        return "corpo da requisição não é um JSON válido"
    if tipo.startswith(("decimal", "float", "finite_number")):
        return f"{campo} deve ser um número"
    if tipo.startswith("int"):
        return f"{campo} deve ser um número inteiro"
    if tipo == "model_attributes_type" or tipo == "dict_type":
        return "corpo da requisição deve ser um objeto JSON"
    return f"{campo}: {msg}" if campo else msg


def mensagem_validacao(exc: RequestValidationError) -> str:
    mensagens = list(dict.fromkeys(_traduzir(e) for e in exc.errors()))
    return "; ".join(mensagens) or "requisição inválida"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"erro": mensagem_validacao(exc)})

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"erro": _HTTP_TRADUZIDO.get(str(exc.detail), str(exc.detail))},
            headers=getattr(exc, "headers", None),
        )
