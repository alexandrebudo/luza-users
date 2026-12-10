"""scripts/ambiente.py: o pipeline promove versões só por ele, então ele precisa ser à prova de erro."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("ambiente", RAIZ / "scripts" / "ambiente.py")
ambiente = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ambiente)


def test_ambiente_vazio_tem_so_o_namespace():
    texto = ambiente.conteudo("hml")
    assert "namespace: luza-users-hml" in texto and "luza-users/base" not in texto and "newTag" not in texto


def test_ambiente_publicado_aponta_imagem_do_acr_na_tag():
    texto = ambiente.conteudo("dev", "acrbudolab42", "3cc1b5c")
    assert "../../apps/luza-users/base" in texto
    assert "newName: acrbudolab42.azurecr.io/luza-users" in texto
    assert "newTag: 3cc1b5c" in texto
    assert "namespace: luza-users-dev" in texto
    assert "value: nginx-dev" in texto  # ingress compartilhado do ambiente (ADR-004)


def test_cada_ambiente_usa_o_proprio_ingress():
    for amb in ("dev", "hml", "prd"):
        assert f"value: nginx-{amb}" in ambiente.conteudo(amb, "acrbudolab42", "3cc1b5c")


@pytest.mark.parametrize(
    ("amb", "acr", "tag"),
    [
        ("qa", None, None),  # ambiente inexistente
        ("dev", "acrbudolab42", None),  # só um dos dois
        ("dev", None, "3cc1b5c"),
        ("dev", "ACR_Maiusculo", "3cc1b5c"),  # nome de ACR inválido
        ("dev", "acr", "3cc1b5c"),  # curto demais
        ("dev", "acrbudolab42", "latest"),  # tag mutável não entra
        ("dev", "acrbudolab42", "3cc1b5c; rm -rf"),  # injeção
        ("dev", "acrbudolab42", "abc12"),  # SHA curto demais
    ],
)
def test_recusa_parametros_invalidos(amb, acr, tag):
    with pytest.raises(ValueError):
        ambiente.conteudo(amb, acr, tag)


def test_le_a_tag_publicada_e_vazio_quando_nao_ha(tmp_path):
    (tmp_path / "dev").mkdir()
    (tmp_path / "prd").mkdir()
    (tmp_path / "dev" / "kustomization.yaml").write_text(ambiente.conteudo("dev", "acrbudolab42", "3cc1b5c"))
    (tmp_path / "prd" / "kustomization.yaml").write_text(ambiente.conteudo("prd"))
    assert ambiente.tag_publicada("dev", tmp_path) == "3cc1b5c"
    assert ambiente.tag_publicada("prd", tmp_path) == ""


def test_cli_devolve_erro_sem_escrever_arquivo():
    antes = (RAIZ / "gitops/envs/dev/kustomization.yaml").read_text()
    assert ambiente.main(["gerar", "dev", "--acr", "X", "--tag", "zz"]) == 2
    assert (RAIZ / "gitops/envs/dev/kustomization.yaml").read_text() == antes


@pytest.mark.parametrize("amb", ["dev", "hml", "prd"])
def test_arquivos_versionados_estao_como_o_gerador_produziria(amb):
    atual = (RAIZ / f"gitops/envs/{amb}/kustomization.yaml").read_text()
    tag = ambiente.tag_publicada(amb)
    if tag:
        acr = atual.split("newName: ")[1].split(".azurecr.io")[0]
        assert atual == ambiente.conteudo(amb, acr, tag)
    else:
        assert atual == ambiente.conteudo(amb)


@pytest.mark.skipif(not shutil.which("kustomize") and not shutil.which("kubectl"), reason="sem kustomize/kubectl")
@pytest.mark.parametrize("amb", ["dev", "hml", "prd"])
def test_manifestos_renderizam_com_versao_publicada(tmp_path, amb):
    destino = tmp_path / "gitops"
    shutil.copytree(RAIZ / "gitops", destino)
    (destino / "envs" / amb / "kustomization.yaml").write_text(ambiente.conteudo(amb, "acrbudolab42", "3cc1b5c"))
    cmd = ["kustomize", "build"] if shutil.which("kustomize") else ["kubectl", "kustomize"]
    saida = subprocess.run([*cmd, str(destino / "envs" / amb)], capture_output=True, text=True, check=True).stdout  # noqa: S603
    assert f"namespace: luza-users-{amb}" in saida
    assert "image: acrbudolab42.azurecr.io/luza-users:3cc1b5c" in saida
    assert "kind: PersistentVolumeClaim" in saida and "runAsNonRoot: true" in saida
    assert f"ingressClassName: nginx-{amb}" in saida and "path: /usuarios(/|$)(.*)" in saida
    assert "type: LoadBalancer" not in saida  # IP só no ingress compartilhado
