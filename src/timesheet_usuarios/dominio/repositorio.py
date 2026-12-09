"""Porta de persistência (ARQ-03). Implementada na infraestrutura."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from timesheet_usuarios.dominio.usuario import Status, Usuario


@dataclass(frozen=True)
class FiltroUsuarios:
    status: Status | None = None
    departamento: str | None = None
    funcao: str | None = None
    cargo: str | None = None
    gestor_matricula: str | None = None
    busca: str | None = None
    atualizado_desde: datetime | None = None


class RepositorioUsuarios(Protocol):
    def obter(self, matricula: str) -> Usuario | None: ...

    def listar(self, filtro: FiltroUsuarios, limite: int, offset: int) -> list[Usuario]: ...

    def contar(self, filtro: FiltroUsuarios) -> int: ...

    def adicionar(self, usuario: Usuario) -> None:
        """Levanta UsuarioDuplicado se matrícula, CPF ou e-mail já existirem."""

    def salvar(self, usuario: Usuario, versao_anterior: int) -> None:
        """Grava se a versão no banco ainda for versao_anterior; senão ConflitoDeVersao (TXD-04)."""

    def remover(self, matricula: str) -> bool: ...
