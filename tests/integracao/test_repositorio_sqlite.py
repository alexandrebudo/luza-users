"""Adaptador contra SQLite real em arquivo temporário (TST-03)."""

from datetime import UTC, datetime

import pytest

from tests.apoio import CPF_VALIDO_2, CPF_VALIDO_3, dados
from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import ConflitoDeVersao, UsuarioDuplicado
from timesheet_usuarios.dominio.repositorio import FiltroUsuarios
from timesheet_usuarios.dominio.usuario import Status, Usuario
from timesheet_usuarios.infraestrutura.repositorio_sqlite import RepositorioSqlite

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
T1 = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


@pytest.fixture
def caminho(tmp_path):
    return str(tmp_path / "sub" / "usuarios.db")


@pytest.fixture
def repo(caminho):
    return RepositorioSqlite(caminho)


def _tres(repo):
    repo.adicionar(Usuario.novo("1001", dados(), T0))
    repo.adicionar(
        Usuario.novo(
            "1002",
            dados(nome_completo="João Pereira", cpf=Cpf(CPF_VALIDO_2), email="joao@luza.com.br", status=Status.INATIVO),
            T0,
        )
    )
    repo.adicionar(
        Usuario.novo(
            "1003",
            dados(nome_completo="Ana Costa", cpf=Cpf(CPF_VALIDO_3), email="ana@luza.com.br", departamento="Comercial"),
            T1,
        )
    )


def test_grava_e_le_todos_os_campos_sem_perda(repo):
    original = Usuario.novo("1001", dados(telefone="11988887777"), T0)
    repo.adicionar(original)
    assert repo.obter("1001") == original


def test_cria_pasta_do_banco_e_dados_sobrevivem_a_reabertura(caminho):
    RepositorioSqlite(caminho).adicionar(Usuario.novo("1001", dados(), T0))
    assert RepositorioSqlite(caminho).obter("1001") is not None


def test_obter_inexistente_devolve_none(repo):
    assert repo.obter("nada") is None


@pytest.mark.parametrize(
    ("matricula", "alteracao", "campo"),
    [
        ("1001", {"cpf": Cpf(CPF_VALIDO_2), "email": "x@luza.com.br"}, "matricula"),
        ("2002", {"email": "x@luza.com.br"}, "cpf"),
        ("2002", {"cpf": Cpf(CPF_VALIDO_2)}, "email"),
    ],
)
def test_unicidade_de_matricula_cpf_e_email(repo, matricula, alteracao, campo):
    repo.adicionar(Usuario.novo("1001", dados(), T0))
    with pytest.raises(UsuarioDuplicado) as e:
        repo.adicionar(Usuario.novo(matricula, dados(**alteracao), T0))
    assert e.value.campo == campo


def test_filtros_busca_e_sincronizacao_incremental(repo):
    _tres(repo)
    mats = lambda f: [u.matricula for u in repo.listar(f, 100, 0)]  # noqa: E731
    assert mats(FiltroUsuarios()) == ["1003", "1002", "1001"], "ordem alfabética por nome"
    assert mats(FiltroUsuarios(status=Status.INATIVO)) == ["1002"]
    assert mats(FiltroUsuarios(departamento="Comercial")) == ["1003"]
    assert mats(FiltroUsuarios(busca="joao@")) == ["1002"]
    assert mats(FiltroUsuarios(busca="100")) == ["1003", "1002", "1001"]
    assert mats(FiltroUsuarios(atualizado_desde=T1)) == ["1003"]
    assert repo.contar(FiltroUsuarios(status=Status.ATIVO)) == 2


def test_busca_trata_entrada_maliciosa_como_texto(repo):
    _tres(repo)
    assert repo.listar(FiltroUsuarios(busca="' OR 1=1 --"), 100, 0) == []
    assert repo.contar(FiltroUsuarios()) == 3


def test_paginacao(repo):
    _tres(repo)
    assert [u.matricula for u in repo.listar(FiltroUsuarios(), 2, 0)] == ["1003", "1002"]
    assert [u.matricula for u in repo.listar(FiltroUsuarios(), 2, 2)] == ["1001"]


def test_salvar_com_versao_certa_grava(repo):
    u = Usuario.novo("1001", dados(), T0)
    repo.adicionar(u)
    repo.salvar(u.alterar(dados(cargo="Coordenadora"), T1), versao_anterior=1)
    lido = repo.obter("1001")
    assert (lido.versao, lido.dados.cargo, lido.criado_em) == (2, "Coordenadora", T0)


def test_salvar_com_versao_velha_levanta_conflito_e_nao_grava(repo):
    u = Usuario.novo("1001", dados(), T0)
    repo.adicionar(u)
    repo.salvar(u.alterar(dados(cargo="Primeira"), T1), versao_anterior=1)
    with pytest.raises(ConflitoDeVersao) as e:
        repo.salvar(u.alterar(dados(cargo="Segunda"), T1), versao_anterior=1)
    assert e.value.atual == 2
    assert repo.obter("1001").dados.cargo == "Primeira"


def test_salvar_com_email_de_outro_usuario_levanta_duplicado(repo):
    _tres(repo)
    u = repo.obter("1001")
    with pytest.raises(UsuarioDuplicado) as e:
        repo.salvar(u.alterar(dados(email="ana@luza.com.br"), T1), versao_anterior=1)
    assert e.value.campo == "email"


def test_remover(repo):
    repo.adicionar(Usuario.novo("1001", dados(), T0))
    assert repo.remover("1001") is True
    assert repo.remover("1001") is False


def test_verificar_conexao(repo):
    assert repo.verificar() is True


def test_matricula_repetida_tem_prioridade_quando_tudo_se_repete(repo):
    repo.adicionar(Usuario.novo("1001", dados(), T0))
    with pytest.raises(UsuarioDuplicado) as e:
        repo.adicionar(Usuario.novo("1001", dados(), T0))
    assert e.value.campo == "matricula"
