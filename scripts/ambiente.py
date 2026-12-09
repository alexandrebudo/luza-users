#!/usr/bin/env python3
"""Gera e lê o kustomization de um ambiente GitOps (gitops/envs/<ambiente>).

Uso:
  ambiente.py gerar <dev|hml|prd>                      só o namespace (ambiente vazio)
  ambiente.py gerar <dev|hml|prd> --acr NOME --tag SHA  namespace + luza-users na versão SHA
  ambiente.py tag <dev|hml|prd>                         imprime a tag publicada (vazio se nenhuma)

O arquivo é sempre regenerado inteiro, a partir dos parâmetros: o pipeline nunca edita YAML à mão.
"""

import argparse
import re
import sys
from pathlib import Path

AMBIENTES = ("dev", "hml", "prd")
RAIZ = Path(__file__).resolve().parent.parent / "gitops" / "envs"
_ACR = re.compile(r"^[a-z0-9]{5,50}$")
_TAG = re.compile(r"^[0-9a-f]{7,40}$")


def conteudo(ambiente: str, acr: str | None = None, tag: str | None = None) -> str:
    if ambiente not in AMBIENTES:
        raise ValueError(f"ambiente inválido: {ambiente}")
    if (acr is None) != (tag is None):
        raise ValueError("informe --acr e --tag juntos")
    linhas = [
        "# Gerado por scripts/ambiente.py — não edite à mão.",
        f"namespace: {ambiente}",
        "resources:",
        "  - namespace.yaml",
    ]
    if acr is not None:
        if not _ACR.match(acr):
            raise ValueError(f"nome de ACR inválido: {acr}")
        if not _TAG.match(tag):
            raise ValueError(f"tag inválida (esperado SHA do git): {tag}")
        linhas += [
            "  - ../../apps/luza-users/base",
            "images:",
            "  - name: luza-users",
            f"    newName: {acr}.azurecr.io/luza-users",
            f"    newTag: {tag}",
        ]
    return "\n".join(linhas) + "\n"


def tag_publicada(ambiente: str, raiz: Path = RAIZ) -> str:
    arquivo = raiz / ambiente / "kustomization.yaml"
    m = re.search(r"^\s+newTag:\s*(\S+)\s*$", arquivo.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else ""


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gerar")
    g.add_argument("ambiente", choices=AMBIENTES)
    g.add_argument("--acr")
    g.add_argument("--tag")
    t = sub.add_parser("tag")
    t.add_argument("ambiente", choices=AMBIENTES)
    a = p.parse_args(argv)
    if a.cmd == "tag":
        print(tag_publicada(a.ambiente))
        return 0
    try:
        texto = conteudo(a.ambiente, a.acr, a.tag)
    except ValueError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    (RAIZ / a.ambiente / "kustomization.yaml").write_text(texto, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
