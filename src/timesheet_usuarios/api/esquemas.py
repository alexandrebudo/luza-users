"""Contratos HTTP (API-01, API-04): separados da entidade de domínio."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.usuario import DadosCadastrais, Status, TipoContratacao, Usuario


class _Cadastrais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome_completo: str = Field(max_length=150, examples=["Maria da Silva"])
    cpf: str = Field(
        max_length=14, description="Com ou sem máscara; devolvido só com dígitos", examples=["529.982.247-25"]
    )
    email: str = Field(max_length=254, examples=["maria@luza.com.br"])
    telefone: str | None = Field(default=None, max_length=20)
    cargo: str = Field(max_length=80, description="Cargo formal (RH)", examples=["Analista de Sistemas"])
    funcao: str = Field(max_length=80, description="Papel em projetos", examples=["Desenvolvedora Back-end"])
    senioridade: str | None = Field(default=None, max_length=20)
    departamento: str | None = Field(default=None, max_length=80)
    centro_custo: str | None = Field(default=None, max_length=30)
    gestor_matricula: str | None = Field(default=None, max_length=20)
    tipo_contratacao: TipoContratacao = TipoContratacao.CLT
    data_admissao: date | None = None
    data_desligamento: date | None = None
    jornada_semanal_horas: Decimal = Field(default=Decimal("40"), max_digits=4, decimal_places=1)
    custo_hora: Decimal | None = Field(
        default=None, max_digits=10, decimal_places=2, description="R$ por hora (custo interno)"
    )
    valor_hora_venda: Decimal | None = Field(
        default=None, max_digits=10, decimal_places=2, description="R$ por hora (venda)"
    )
    localidade: str | None = Field(default=None, max_length=80)
    status: Status = Status.ATIVO

    def para_dominio(self) -> DadosCadastrais:
        valores = self.model_dump(exclude={"matricula"})
        valores["cpf"] = Cpf(valores["cpf"])
        return DadosCadastrais(**valores)


class UsuarioCriacao(_Cadastrais):
    matricula: str = Field(max_length=20, examples=["1001"])


class UsuarioAlteracao(_Cadastrais):
    versao: int = Field(ge=1, description="Versão lida no GET; protege contra sobrescrita (409 se mudou)")


class UsuarioSaida(BaseModel):
    matricula: str
    nome_completo: str
    cpf: str
    email: str
    telefone: str | None
    cargo: str
    funcao: str
    senioridade: str | None
    departamento: str | None
    centro_custo: str | None
    gestor_matricula: str | None
    tipo_contratacao: TipoContratacao
    data_admissao: date | None
    data_desligamento: date | None
    jornada_semanal_horas: Decimal
    custo_hora: Decimal | None
    valor_hora_venda: Decimal | None
    localidade: str | None
    status: Status
    criado_em: datetime
    atualizado_em: datetime
    versao: int

    @classmethod
    def de(cls, u: Usuario) -> "UsuarioSaida":
        d = u.dados
        return cls(
            matricula=u.matricula,
            criado_em=u.criado_em,
            atualizado_em=u.atualizado_em,
            versao=u.versao,
            **{**d.__dict__, "cpf": d.cpf.valor},
        )


CAMPOS_CSV = list(UsuarioSaida.model_fields)
