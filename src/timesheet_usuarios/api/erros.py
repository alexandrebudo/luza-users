"""Erros HTTP em RFC 9457 Problem Details (API-02)."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from timesheet_usuarios.dominio.erros import ConflitoDeVersao, DadoInvalido, UsuarioDuplicado, UsuarioNaoEncontrado

log = logging.getLogger(__name__)
TIPO = "https://luza.com.br/problemas/"


def problema(status: int, tipo: str, titulo: str, detalhe: str, **extras) -> JSONResponse:
    corpo = {"type": TIPO + tipo, "title": titulo, "status": status, "detail": detalhe, **extras}
    return JSONResponse(corpo, status_code=status, media_type="application/problem+json")


def registrar_tratadores(app: FastAPI) -> None:
    @app.exception_handler(DadoInvalido)
    async def _dado_invalido(_: Request, e: DadoInvalido):
        return problema(422, "dado-invalido", "Dado inválido", str(e), erros=[{"campo": e.campo, "motivo": e.motivo}])

    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, e: RequestValidationError):
        erros = [
            {"campo": ".".join(str(p) for p in err["loc"][1:]) or "corpo", "motivo": err["msg"]} for err in e.errors()
        ]
        return problema(422, "dado-invalido", "Dado inválido", "Corrija os campos indicados.", erros=erros)

    @app.exception_handler(UsuarioNaoEncontrado)
    async def _nao_encontrado(_: Request, e: UsuarioNaoEncontrado):
        return problema(404, "nao-encontrado", "Usuário não encontrado", str(e))

    @app.exception_handler(UsuarioDuplicado)
    async def _duplicado(_: Request, e: UsuarioDuplicado):
        return problema(409, "duplicado", "Usuário duplicado", str(e), campo=e.campo)

    @app.exception_handler(ConflitoDeVersao)
    async def _conflito(_: Request, e: ConflitoDeVersao):
        return problema(409, "conflito-de-versao", "Conflito de versão", str(e), versao_atual=e.atual)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        return problema(e.status_code, "http", "Erro HTTP", str(e.detail))

    @app.exception_handler(Exception)
    async def _inesperado(_: Request, e: Exception):
        log.error("erro inesperado", exc_info=e)
        return problema(500, "erro-interno", "Erro interno", "Erro inesperado. Tente de novo mais tarde.")
