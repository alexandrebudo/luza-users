from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from tests.apoio import dados
from timesheet_usuarios.dominio.erros import DadoInvalido
from timesheet_usuarios.dominio.usuario import Usuario

AGORA = datetime(2026, 12, 1, tzinfo=UTC)


def test_novo_usuario_nasce_na_versao_1_com_datas_iguais():
    u = Usuario.novo("1001", dados(), AGORA)
    assert (u.versao, u.criado_em, u.atualizado_em) == (1, AGORA, AGORA)


def test_alterar_incrementa_versao_e_preserva_criacao():
    u = Usuario.novo("1001", dados(), AGORA)
    depois = datetime(2026, 12, 2, tzinfo=UTC)
    alterado = u.alterar(dados(cargo="Coordenadora"), depois)
    assert (alterado.versao, alterado.criado_em, alterado.atualizado_em) == (2, AGORA, depois)
    assert u.versao == 1, "entidade é imutável"


@pytest.mark.parametrize("matricula", ["", "a" * 21, "10 01", "10/01", "<script>"])
def test_rejeita_matricula_fora_do_padrao(matricula):
    with pytest.raises(DadoInvalido) as e:
        Usuario.novo(matricula, dados(), AGORA)
    assert e.value.campo == "matricula"


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("nome_completo", "Al"),
        ("nome_completo", "x" * 151),
        ("email", "sem-arroba"),
        ("email", "a@b"),
        ("cargo", " "),
        ("funcao", ""),
        ("telefone", "1234"),
        ("jornada_semanal_horas", Decimal("60.5")),
        ("jornada_semanal_horas", Decimal("-1")),
        ("custo_hora", Decimal("-0.01")),
        ("valor_hora_venda", Decimal("-10")),
    ],
)
def test_rejeita_dado_cadastral_invalido(campo, valor):
    with pytest.raises(DadoInvalido) as e:
        dados(**{campo: valor})
    assert e.value.campo == campo


def test_rejeita_desligamento_antes_da_admissao():
    with pytest.raises(DadoInvalido) as e:
        dados(data_admissao=date(2026, 5, 1), data_desligamento=date(2026, 4, 30))
    assert e.value.campo == "data_desligamento"


def test_aceita_desligamento_no_mesmo_dia_da_admissao():
    d = dados(data_admissao=date(2026, 5, 1), data_desligamento=date(2026, 5, 1))
    assert d.data_desligamento == date(2026, 5, 1)


def test_normaliza_nome_email_e_telefone():
    d = dados(nome_completo="  Maria  ", email=" Maria@LUZA.com.br ", telefone="(11) 98888-7777")
    assert (d.nome_completo, d.email, d.telefone) == ("Maria", "maria@luza.com.br", "11988887777")


def test_dinheiro_e_decimal_sem_perda():
    assert dados(custo_hora=Decimal("0.1") + Decimal("0.2")).custo_hora == Decimal("0.3")
