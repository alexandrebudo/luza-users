"""Erros de domínio (CC-04): explícitos, sem códigos mágicos."""


class ErroDeDominio(Exception):
    """Base de todos os erros de domínio."""


class DadoInvalido(ErroDeDominio):
    def __init__(self, campo: str, motivo: str):
        super().__init__(f"{campo}: {motivo}")
        self.campo = campo
        self.motivo = motivo


class UsuarioNaoEncontrado(ErroDeDominio):
    def __init__(self, matricula: str):
        super().__init__(f"Usuário {matricula} não encontrado")
        self.matricula = matricula


class UsuarioDuplicado(ErroDeDominio):
    def __init__(self, campo: str):
        super().__init__(f"Já existe usuário com este(a) {campo}")
        self.campo = campo


class ConflitoDeVersao(ErroDeDominio):
    def __init__(self, matricula: str, esperada: int, atual: int):
        super().__init__(f"Usuário {matricula} foi alterado por outra pessoa (versão {esperada}, atual {atual})")
        self.esperada = esperada
        self.atual = atual
