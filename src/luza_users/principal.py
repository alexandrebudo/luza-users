"""Raiz de composição (DI-03): único lugar que conhece as implementações concretas."""

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from luza_users.api.erros import registrar_tratadores
from luza_users.api.rotas import criar_rotas
from luza_users.aplicacao.relogio import Relogio
from luza_users.aplicacao.servico_usuarios import ServicoUsuarios
from luza_users.infraestrutura.logs import configurar_logs
from luza_users.infraestrutura.relogio_sistema import RelogioSistema
from luza_users.infraestrutura.repositorio_sqlite import RepositorioSqlite

log = logging.getLogger("luza_users.http")


def criar_app(caminho_banco: str | None = None, relogio: Relogio | None = None) -> FastAPI:
    caminho = caminho_banco or os.getenv("DB_PATH", "/data/usuarios.db")
    repositorio = RepositorioSqlite(caminho)
    servico = ServicoUsuarios(repositorio, relogio or RelogioSistema())

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI):
        log.info("serviço iniciado")
        yield
        log.info("serviço encerrado")

    app = FastAPI(
        title="LUZA — Cadastro de Usuários",
        version="1.1.0",
        lifespan=ciclo_de_vida,
        description="Cadastro de colaboradores da LUZA, base do Timesheet (PSA). Sem autenticação: ver ADR-002.",
    )
    registrar_tratadores(app)
    app.include_router(criar_rotas(servico, repositorio.verificar))

    @app.middleware("http")
    async def registrar_requisicao(request: Request, call_next):
        correlation_id = request.headers.get("x-correlation-id") or uuid.uuid4().hex
        inicio = time.perf_counter()
        resposta = await call_next(request)
        resposta.headers["X-Correlation-Id"] = correlation_id
        if not request.url.path.startswith("/health"):
            log.info(
                "requisição",
                extra={
                    "http_method": request.method,
                    "http_path": request.url.path,
                    "http_status": resposta.status_code,
                    "duracao_ms": round((time.perf_counter() - inicio) * 1000, 1),
                    "correlation_id": correlation_id,
                    "trace": request.headers.get("traceparent"),
                },
            )
        return resposta

    return app


def app() -> FastAPI:
    """Fábrica usada pelo uvicorn (--factory)."""
    configurar_logs(os.getenv("LOG_LEVEL", "INFO"))
    return criar_app()
