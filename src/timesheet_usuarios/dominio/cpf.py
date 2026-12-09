"""Value object Cpf (CC-05): validado na construção, guarda só dígitos."""

import re
from dataclasses import dataclass

from timesheet_usuarios.dominio.erros import DadoInvalido


def _digitos_verificadores_conferem(cpf: str) -> bool:
    for n in (9, 10):
        soma = sum(int(cpf[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10) % 11 % 10 != int(cpf[n]):
            return False
    return True


@dataclass(frozen=True)
class Cpf:
    valor: str

    def __post_init__(self):
        digitos = re.sub(r"\D", "", self.valor or "")
        if len(digitos) != 11 or digitos == digitos[0] * 11 or not _digitos_verificadores_conferem(digitos):
            raise DadoInvalido("cpf", "CPF inválido")
        object.__setattr__(self, "valor", digitos)

    def formatado(self) -> str:
        v = self.valor
        return f"{v[:3]}.{v[3:6]}.{v[6:9]}-{v[9:]}"

    def __str__(self) -> str:
        return self.valor
