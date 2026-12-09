"""Construtores de dados de teste e dublês (relógio fixo, repositório em memória)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import ConflitoDeVersao, UsuarioDuplicado
from timesheet_usuarios.dominio.usuario import DadosCadastrais

CPF_VALIDO = "529.982.247-25"
CPF_VALIDO_2 = "111.444.777-35"
CPF_VALIDO_3 = "390.533.447-05"


class RelogioFixo:
    def __init__(self, inicio=datetime(2026, 12, 1, 12, 0, tzinfo=UTC)):
        self.atual = inicio

    def agora(self):
        return self.atual

    def avancar(self, minutos=1):
        self.atual += timedelta(minutes=minutos)


def dados(**alteracoes) -> DadosCadastrais:
    base = dict(
        nome_completo="Maria da Silva",
        cpf=Cpf(CPF_VALIDO),
        email="maria@luza.com.br",
        cargo="Analista de Sistemas",
        funcao="Desenvolvedora Back-end",
        departamento="Engenharia",
        custo_hora=Decimal("95.50"),
    )
    base.update(alteracoes)
    return DadosCadastrais(**base)


def corpo_api(**alteracoes) -> dict:
    base = {
        "matricula": "1001",
        "nome_completo": "Maria da Silva",
        "cpf": CPF_VALIDO,
        "email": "maria@luza.com.br",
        "telefone": "(11) 98888-7777",
        "cargo": "Analista de Sistemas",
        "funcao": "Desenvolvedora Back-end",
        "departamento": "Engenharia",
        "tipo_contratacao": "CLT",
        "data_admissao": "2026-01-05",
        "custo_hora": "95.50",
    }
    base.update(alteracoes)
    return base


class RepositorioEmMemoria:
    """Dublê fiel da porta: mesmas regras de unicidade e de versão do adaptador real."""

    def __init__(self):
        self.itens = {}

    def obter(self, matricula):
        return self.itens.get(matricula)

    def listar(self, filtro, limite, offset):
        return sorted(self.itens.values(), key=lambda u: u.dados.nome_completo)[offset : offset + limite]

    def contar(self, filtro):
        return len(self.itens)

    def _checar_unicos(self, u):
        for outro in self.itens.values():
            if outro.matricula == u.matricula:
                continue
            if outro.dados.cpf == u.dados.cpf:
                raise UsuarioDuplicado("cpf")
            if outro.dados.email == u.dados.email:
                raise UsuarioDuplicado("email")

    def adicionar(self, u):
        if u.matricula in self.itens:
            raise UsuarioDuplicado("matricula")
        self._checar_unicos(u)
        self.itens[u.matricula] = u

    def salvar(self, u, versao_anterior):
        atual = self.itens[u.matricula]
        if atual.versao != versao_anterior:
            raise ConflitoDeVersao(u.matricula, versao_anterior, atual.versao)
        self._checar_unicos(u)
        self.itens[u.matricula] = u

    def remover(self, matricula):
        return self.itens.pop(matricula, None) is not None
