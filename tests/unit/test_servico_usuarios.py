import pytest

from tests.apoio import CPF_VALIDO_2, RelogioFixo, RepositorioEmMemoria, dados
from timesheet_usuarios.aplicacao.servico_usuarios import ServicoUsuarios
from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import ConflitoDeVersao, UsuarioDuplicado, UsuarioNaoEncontrado
from timesheet_usuarios.dominio.repositorio import FiltroUsuarios


@pytest.fixture
def ctx():
    relogio = RelogioFixo()
    return ServicoUsuarios(RepositorioEmMemoria(), relogio), relogio


def test_cadastrar_usa_o_relogio_injetado(ctx):
    servico, relogio = ctx
    assert servico.cadastrar("1001", dados()).criado_em == relogio.agora()


def test_cadastrar_matricula_repetida_falha(ctx):
    servico, _ = ctx
    servico.cadastrar("1001", dados())
    with pytest.raises(UsuarioDuplicado):
        servico.cadastrar("1001", dados(cpf=Cpf(CPF_VALIDO_2), email="outra@luza.com.br"))


def test_alterar_com_versao_atual_grava_e_avanca_versao(ctx):
    servico, relogio = ctx
    servico.cadastrar("1001", dados())
    relogio.avancar()
    alterado = servico.alterar("1001", dados(cargo="Coordenadora"), versao=1)
    assert (alterado.versao, servico.obter("1001").dados.cargo) == (2, "Coordenadora")
    assert alterado.atualizado_em == relogio.agora()


def test_alterar_com_versao_desatualizada_nao_sobrescreve(ctx):
    servico, _ = ctx
    servico.cadastrar("1001", dados())
    servico.alterar("1001", dados(cargo="Cargo A"), versao=1)
    with pytest.raises(ConflitoDeVersao):
        servico.alterar("1001", dados(cargo="Cargo B"), versao=1)
    assert servico.obter("1001").dados.cargo == "Cargo A"


@pytest.mark.parametrize("operacao", ["obter", "excluir"])
def test_matricula_inexistente_gera_nao_encontrado(ctx, operacao):
    servico, _ = ctx
    with pytest.raises(UsuarioNaoEncontrado):
        getattr(servico, operacao)("9999")


def test_alterar_inexistente_gera_nao_encontrado(ctx):
    servico, _ = ctx
    with pytest.raises(UsuarioNaoEncontrado):
        servico.alterar("9999", dados(), versao=1)


def test_listar_devolve_itens_e_total(ctx):
    servico, _ = ctx
    servico.cadastrar("1001", dados())
    itens, total = servico.listar(FiltroUsuarios(), 10, 0)
    assert (len(itens), total) == (1, 1)
