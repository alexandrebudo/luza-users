"""Casos de uso do cadastro (ARQ-02: orquestram; regras ficam no domínio)."""

from timesheet_usuarios.aplicacao.relogio import Relogio
from timesheet_usuarios.dominio.erros import UsuarioNaoEncontrado
from timesheet_usuarios.dominio.repositorio import FiltroUsuarios, RepositorioUsuarios
from timesheet_usuarios.dominio.usuario import DadosCadastrais, Usuario


class ServicoUsuarios:
    def __init__(self, repositorio: RepositorioUsuarios, relogio: Relogio):
        self._repo = repositorio
        self._relogio = relogio

    def cadastrar(self, matricula: str, dados: DadosCadastrais) -> Usuario:
        usuario = Usuario.novo(matricula, dados, self._relogio.agora())
        self._repo.adicionar(usuario)
        return usuario

    def obter(self, matricula: str) -> Usuario:
        usuario = self._repo.obter(matricula)
        if usuario is None:
            raise UsuarioNaoEncontrado(matricula)
        return usuario

    def listar(self, filtro: FiltroUsuarios, limite: int, offset: int) -> tuple[list[Usuario], int]:
        return self._repo.listar(filtro, limite, offset), self._repo.contar(filtro)

    def alterar(self, matricula: str, dados: DadosCadastrais, versao: int) -> Usuario:
        atual = self.obter(matricula)
        alterado = atual.alterar(dados, self._relogio.agora())
        self._repo.salvar(alterado, versao_anterior=versao)
        return alterado

    def excluir(self, matricula: str) -> None:
        if not self._repo.remover(matricula):
            raise UsuarioNaoEncontrado(matricula)
