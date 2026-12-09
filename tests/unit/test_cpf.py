import pytest

from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import DadoInvalido


@pytest.mark.parametrize("entrada", ["529.982.247-25", "52998224725", " 529 982 247 25 "])
def test_aceita_cpf_valido_com_ou_sem_mascara_e_guarda_so_digitos(entrada):
    assert Cpf(entrada).valor == "52998224725"


@pytest.mark.parametrize(
    "entrada",
    [
        "529.982.247-26",  # dígito verificador errado
        "111.111.111-11",  # todos iguais (passa no cálculo, mas é inválido)
        "1234567890",  # 10 dígitos
        "123456789012",  # 12 dígitos
        "",
        None,
        "abc.def.ghi-jk",
    ],
)
def test_rejeita_cpf_invalido(entrada):
    with pytest.raises(DadoInvalido) as e:
        Cpf(entrada)
    assert e.value.campo == "cpf"


def test_formata_com_mascara():
    assert Cpf("52998224725").formatado() == "529.982.247-25"


def test_cpfs_iguais_sao_iguais_independente_da_mascara():
    assert Cpf("529.982.247-25") == Cpf("52998224725")
