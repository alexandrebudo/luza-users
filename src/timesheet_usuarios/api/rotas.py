"""Rotas HTTP. Não acessam banco (ARQ-04): só o serviço de aplicação."""

import csv
import io
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import FileResponse, JSONResponse

from timesheet_usuarios.api.esquemas import CAMPOS_CSV, UsuarioAlteracao, UsuarioCriacao, UsuarioSaida
from timesheet_usuarios.aplicacao.servico_usuarios import ServicoUsuarios
from timesheet_usuarios.dominio.repositorio import FiltroUsuarios
from timesheet_usuarios.dominio.usuario import Status

log = logging.getLogger(__name__)
STATIC = Path(__file__).parent / "static"
LIMITE_MAXIMO = 5000
_PROBLEMA = {"content": {"application/problem+json": {}}}


def criar_rotas(servico: ServicoUsuarios, banco_ok: Callable[[], bool]) -> APIRouter:
    r = APIRouter()

    def filtro(
        status: Status | None = None,
        departamento: str | None = None,
        funcao: str | None = None,
        cargo: str | None = None,
        gestor_matricula: str | None = None,
        busca: str | None = Query(None, max_length=100, description="Trecho de nome, matrícula ou e-mail"),
        atualizado_desde: datetime | None = Query(None, description="ISO 8601; sincronização incremental"),
    ) -> FiltroUsuarios:
        return FiltroUsuarios(status, departamento, funcao, cargo, gestor_matricula, busca, atualizado_desde)

    @r.get("/health/live", include_in_schema=False)
    def vivo():
        return {"status": "ok"}

    @r.get("/health/ready", include_in_schema=False)
    def pronto():
        try:
            if banco_ok():
                return {"status": "ok"}
        except Exception as e:  # noqa: BLE001 - readiness reporta, não propaga
            log.warning("readiness falhou: %s", type(e).__name__)
        return JSONResponse({"status": "indisponivel"}, status_code=503)

    @r.get(
        "/api/v1/usuarios",
        response_model=list[UsuarioSaida],
        tags=["usuários"],
        summary="Lista usuários (cabeçalho X-Total-Count traz o total do filtro)",
    )
    def listar(
        response: Response,
        f: FiltroUsuarios = Depends(filtro),
        limite: int = Query(500, ge=1, le=LIMITE_MAXIMO),
        offset: int = Query(0, ge=0),
    ):
        itens, total = servico.listar(f, limite, offset)
        response.headers["X-Total-Count"] = str(total)
        return [UsuarioSaida.de(u) for u in itens]

    @r.get("/api/v1/usuarios.csv", tags=["usuários"], summary="Exporta em CSV (;, UTF-8 com BOM)")
    def exportar_csv(f: FiltroUsuarios = Depends(filtro)):
        itens, _ = servico.listar(f, LIMITE_MAXIMO, 0)
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(CAMPOS_CSV)
        for u in itens:
            linha = UsuarioSaida.de(u).model_dump(mode="json")
            w.writerow(["" if linha[c] is None else linha[c] for c in CAMPOS_CSV])
        return Response(
            "﻿" + buf.getvalue(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=usuarios.csv"},
        )

    @r.get("/api/v1/usuarios/{matricula}", response_model=UsuarioSaida, tags=["usuários"], responses={404: _PROBLEMA})
    def obter(matricula: str):
        return UsuarioSaida.de(servico.obter(matricula))

    @r.post(
        "/api/v1/usuarios",
        response_model=UsuarioSaida,
        status_code=201,
        tags=["usuários"],
        responses={409: _PROBLEMA, 422: _PROBLEMA},
    )
    def criar(corpo: UsuarioCriacao, response: Response):
        u = servico.cadastrar(corpo.matricula, corpo.para_dominio())
        response.headers["Location"] = f"/api/v1/usuarios/{u.matricula}"
        return UsuarioSaida.de(u)

    @r.put(
        "/api/v1/usuarios/{matricula}",
        response_model=UsuarioSaida,
        tags=["usuários"],
        responses={404: _PROBLEMA, 409: _PROBLEMA, 422: _PROBLEMA},
    )
    def alterar(matricula: str, corpo: UsuarioAlteracao):
        dados = UsuarioCriacao.model_validate({**corpo.model_dump(exclude={"versao"}), "matricula": matricula})
        return UsuarioSaida.de(servico.alterar(matricula, dados.para_dominio(), corpo.versao))

    @r.delete("/api/v1/usuarios/{matricula}", status_code=204, tags=["usuários"], responses={404: _PROBLEMA})
    def excluir(matricula: str):
        servico.excluir(matricula)
        return Response(status_code=204)

    @r.get("/", include_in_schema=False)
    def tela():
        return FileResponse(STATIC / "index.html")

    return r
