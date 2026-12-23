"""Sobe a API com `python -m app`, lendo HOST e PORT do ambiente."""

import os

import uvicorn


def ler_config() -> tuple[str, int]:
    host = os.environ.get("HOST") or "127.0.0.1"
    porta = os.environ.get("PORT") or "8000"
    if not (porta.isascii() and porta.isdecimal() and len(porta) <= 5 and 1 <= int(porta) <= 65535):
        raise SystemExit(f"PORT deve ser um número entre 1 e 65535 (recebido: {porta!r})")
    return host, int(porta)


if __name__ == "__main__":
    host, porta = ler_config()
    uvicorn.run("app.main:app", host=host, port=porta)
