"""Entidade Usuario e seus invariantes (ARQ-02)."""

import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import DadoInvalido

_MATRICULA = re.compile(r"^[A-Za-z0-9._-]{1,20}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class TipoContratacao(StrEnum):
    CLT = "CLT"
    PJ = "PJ"
    ESTAGIO = "Estágio"
    TEMPORARIO = "Temporário"
    TERCEIRO = "Terceiro"


class Status(StrEnum):
    ATIVO = "Ativo"
    INATIVO = "Inativo"
    AFASTADO = "Afastado"


@dataclass(frozen=True)
class DadosCadastrais:
    """Tudo o que uma pessoa informa ao cadastrar ou alterar um usuário."""

    nome_completo: str
    cpf: Cpf
    email: str
    cargo: str
    funcao: str
    telefone: str | None = None
    senioridade: str | None = None
    departamento: str | None = None
    centro_custo: str | None = None
    gestor_matricula: str | None = None
    tipo_contratacao: TipoContratacao = TipoContratacao.CLT
    data_admissao: date | None = None
    data_desligamento: date | None = None
    jornada_semanal_horas: Decimal = Decimal("40")
    custo_hora: Decimal | None = None
    valor_hora_venda: Decimal | None = None
    localidade: str | None = None
    status: Status = Status.ATIVO

    def __post_init__(self):
        nome = (self.nome_completo or "").strip()
        if not 3 <= len(nome) <= 150:
            raise DadoInvalido("nome_completo", "deve ter entre 3 e 150 caracteres")
        object.__setattr__(self, "nome_completo", nome)
        email = (self.email or "").strip().lower()
        if not _EMAIL.match(email):
            raise DadoInvalido("email", "e-mail inválido")
        object.__setattr__(self, "email", email)
        for campo in ("cargo", "funcao"):
            if len((getattr(self, campo) or "").strip()) < 2:
                raise DadoInvalido(campo, "obrigatório")
        if self.telefone:
            tel = re.sub(r"\D", "", self.telefone)
            if not 10 <= len(tel) <= 13:
                raise DadoInvalido("telefone", "deve ter DDD e número")
            object.__setattr__(self, "telefone", tel)
        if not Decimal("0") <= self.jornada_semanal_horas <= Decimal("60"):
            raise DadoInvalido("jornada_semanal_horas", "deve estar entre 0 e 60")
        for campo in ("custo_hora", "valor_hora_venda"):
            valor = getattr(self, campo)
            if valor is not None and valor < 0:
                raise DadoInvalido(campo, "não pode ser negativo")
        if self.data_admissao and self.data_desligamento and self.data_desligamento < self.data_admissao:
            raise DadoInvalido("data_desligamento", "não pode ser anterior à admissão")


@dataclass(frozen=True)
class Usuario:
    matricula: str
    dados: DadosCadastrais
    criado_em: datetime
    atualizado_em: datetime
    versao: int = field(default=1)

    def __post_init__(self):
        if not _MATRICULA.match(self.matricula or ""):
            raise DadoInvalido("matricula", "use até 20 letras, números, ponto, hífen ou sublinhado")

    @classmethod
    def novo(cls, matricula: str, dados: DadosCadastrais, agora: datetime) -> "Usuario":
        return cls(matricula=matricula, dados=dados, criado_em=agora, atualizado_em=agora, versao=1)

    def alterar(self, dados: DadosCadastrais, agora: datetime) -> "Usuario":
        return replace(self, dados=dados, atualizado_em=agora, versao=self.versao + 1)
