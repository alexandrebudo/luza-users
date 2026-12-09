"""Adaptador SQLite da porta RepositorioUsuarios (ADR-001)."""

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from timesheet_usuarios.dominio.cpf import Cpf
from timesheet_usuarios.dominio.erros import ConflitoDeVersao, UsuarioDuplicado
from timesheet_usuarios.dominio.repositorio import FiltroUsuarios
from timesheet_usuarios.dominio.usuario import DadosCadastrais, Status, TipoContratacao, Usuario

_DDL = """
CREATE TABLE IF NOT EXISTS usuarios (
  matricula TEXT PRIMARY KEY,
  nome_completo TEXT NOT NULL,
  cpf TEXT NOT NULL UNIQUE,
  email TEXT NOT NULL UNIQUE,
  telefone TEXT,
  cargo TEXT NOT NULL,
  funcao TEXT NOT NULL,
  senioridade TEXT,
  departamento TEXT,
  centro_custo TEXT,
  gestor_matricula TEXT,
  tipo_contratacao TEXT NOT NULL,
  data_admissao TEXT,
  data_desligamento TEXT,
  jornada_semanal_horas TEXT NOT NULL,
  custo_hora TEXT,
  valor_hora_venda TEXT,
  localidade TEXT,
  status TEXT NOT NULL,
  criado_em TEXT NOT NULL,
  atualizado_em TEXT NOT NULL,
  versao INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_usuarios_atualizado_em ON usuarios (atualizado_em);
"""
_COLUNAS = [
    "matricula",
    "nome_completo",
    "cpf",
    "email",
    "telefone",
    "cargo",
    "funcao",
    "senioridade",
    "departamento",
    "centro_custo",
    "gestor_matricula",
    "tipo_contratacao",
    "data_admissao",
    "data_desligamento",
    "jornada_semanal_horas",
    "custo_hora",
    "valor_hora_venda",
    "localidade",
    "status",
    "criado_em",
    "atualizado_em",
    "versao",
]


def _txt(v):
    if v is None:
        return None
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    if hasattr(v, "value"):
        return v.value
    return str(v)


def _para_linha(u: Usuario) -> dict:
    d = u.dados
    return {
        "matricula": u.matricula,
        "nome_completo": d.nome_completo,
        "cpf": d.cpf.valor,
        "email": d.email,
        "telefone": d.telefone,
        "cargo": d.cargo,
        "funcao": d.funcao,
        "senioridade": d.senioridade,
        "departamento": d.departamento,
        "centro_custo": d.centro_custo,
        "gestor_matricula": d.gestor_matricula,
        "tipo_contratacao": _txt(d.tipo_contratacao),
        "data_admissao": _txt(d.data_admissao),
        "data_desligamento": _txt(d.data_desligamento),
        "jornada_semanal_horas": _txt(d.jornada_semanal_horas),
        "custo_hora": _txt(d.custo_hora),
        "valor_hora_venda": _txt(d.valor_hora_venda),
        "localidade": d.localidade,
        "status": _txt(d.status),
        "criado_em": _txt(u.criado_em),
        "atualizado_em": _txt(u.atualizado_em),
        "versao": u.versao,
    }


def _de_linha(r: sqlite3.Row) -> Usuario:
    dec = lambda v: Decimal(v) if v is not None else None  # noqa: E731
    dia = lambda v: date.fromisoformat(v) if v else None  # noqa: E731
    dados = DadosCadastrais(
        nome_completo=r["nome_completo"],
        cpf=Cpf(r["cpf"]),
        email=r["email"],
        cargo=r["cargo"],
        funcao=r["funcao"],
        telefone=r["telefone"],
        senioridade=r["senioridade"],
        departamento=r["departamento"],
        centro_custo=r["centro_custo"],
        gestor_matricula=r["gestor_matricula"],
        tipo_contratacao=TipoContratacao(r["tipo_contratacao"]),
        data_admissao=dia(r["data_admissao"]),
        data_desligamento=dia(r["data_desligamento"]),
        jornada_semanal_horas=Decimal(r["jornada_semanal_horas"]),
        custo_hora=dec(r["custo_hora"]),
        valor_hora_venda=dec(r["valor_hora_venda"]),
        localidade=r["localidade"],
        status=Status(r["status"]),
    )
    return Usuario(
        matricula=r["matricula"],
        dados=dados,
        criado_em=datetime.fromisoformat(r["criado_em"]),
        atualizado_em=datetime.fromisoformat(r["atualizado_em"]),
        versao=r["versao"],
    )


def _duplicado(e: sqlite3.IntegrityError) -> UsuarioDuplicado:
    msg = str(e)
    for campo in ("matricula", "cpf", "email"):
        if f"usuarios.{campo}" in msg:
            return UsuarioDuplicado(campo)
    return UsuarioDuplicado("registro")


class RepositorioSqlite:
    def __init__(self, caminho: str):
        self._caminho = caminho
        Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        with self._conexao() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(_DDL)

    @contextmanager
    def _conexao(self):
        con = sqlite3.connect(self._caminho, timeout=5)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def verificar(self) -> bool:
        with self._conexao() as con:
            return con.execute("SELECT 1").fetchone()[0] == 1

    def obter(self, matricula: str) -> Usuario | None:
        with self._conexao() as con:
            r = con.execute("SELECT * FROM usuarios WHERE matricula = ?", [matricula]).fetchone()
        return _de_linha(r) if r else None

    @staticmethod
    def _onde(filtro: FiltroUsuarios) -> tuple[str, list]:
        sql, args = " WHERE 1=1", []
        for coluna in ("departamento", "funcao", "cargo", "gestor_matricula"):
            valor = getattr(filtro, coluna)
            if valor:
                sql += f" AND {coluna} = ?"
                args.append(valor)
        if filtro.status:
            sql += " AND status = ?"
            args.append(filtro.status.value)
        if filtro.busca:
            sql += " AND (nome_completo LIKE ? OR matricula LIKE ? OR email LIKE ?)"
            args += [f"%{filtro.busca}%"] * 3
        if filtro.atualizado_desde:
            sql += " AND atualizado_em >= ?"
            args.append(filtro.atualizado_desde.isoformat())
        return sql, args

    def listar(self, filtro: FiltroUsuarios, limite: int, offset: int) -> list[Usuario]:
        onde, args = self._onde(filtro)
        with self._conexao() as con:
            rows = con.execute(
                f"SELECT * FROM usuarios{onde} ORDER BY nome_completo, matricula LIMIT ? OFFSET ?",
                args + [limite, offset],
            ).fetchall()
        return [_de_linha(r) for r in rows]

    def contar(self, filtro: FiltroUsuarios) -> int:
        onde, args = self._onde(filtro)
        with self._conexao() as con:
            return con.execute(f"SELECT COUNT(*) FROM usuarios{onde}", args).fetchone()[0]

    def adicionar(self, usuario: Usuario) -> None:
        linha = _para_linha(usuario)
        try:
            with self._conexao() as con:
                con.execute(
                    f"INSERT INTO usuarios ({', '.join(linha)}) VALUES ({', '.join('?' * len(linha))})",
                    list(linha.values()),
                )
        except sqlite3.IntegrityError as e:
            if self.obter(usuario.matricula) is not None:
                raise UsuarioDuplicado("matricula") from e
            raise _duplicado(e) from e

    def salvar(self, usuario: Usuario, versao_anterior: int) -> None:
        linha = _para_linha(usuario)
        linha.pop("matricula")
        linha.pop("criado_em")
        sets = ", ".join(f"{k} = ?" for k in linha)
        try:
            with self._conexao() as con:
                n = con.execute(
                    f"UPDATE usuarios SET {sets} WHERE matricula = ? AND versao = ?",
                    list(linha.values()) + [usuario.matricula, versao_anterior],
                ).rowcount
                if n == 0:
                    atual = con.execute(
                        "SELECT versao FROM usuarios WHERE matricula = ?", [usuario.matricula]
                    ).fetchone()
                    raise ConflitoDeVersao(usuario.matricula, versao_anterior, atual[0] if atual else 0)
        except sqlite3.IntegrityError as e:
            raise _duplicado(e) from e

    def remover(self, matricula: str) -> bool:
        with self._conexao() as con:
            return con.execute("DELETE FROM usuarios WHERE matricula = ?", [matricula]).rowcount > 0
