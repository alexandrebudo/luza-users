"""scripts/verificar.sh decide se uma promoção fica ou é revertida. Testado com dublês de az, kubectl e curl."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(not shutil.which("bash"), reason="sem bash")

DUBLES = {
    "az": "#!/bin/sh\nexit 0\n",
    "kubelogin": "#!/bin/sh\nexit 0\n",
    "kubectl": """#!/bin/sh
[ -n "$KUBECTL_LOG" ] && echo "$*" >> "$KUBECTL_LOG"
case "$*" in
  *"get deploy"*) printf '%s' "$FAKE_IMAGEM" ;;
  *"rollout status"*) exit "${FAKE_ROLLOUT:-0}" ;;
  *"get ingress"*) printf '%s' "$FAKE_IP" ;;
  *) exit 0 ;;
esac
""",
    "curl": "#!/bin/sh\nprintf '%s' \"${FAKE_HTTP:-200}\"\n",
    "sleep": "#!/bin/sh\nexit 0\n",
}


def rodar(tmp_path, **fake):
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    for nome, corpo in DUBLES.items():
        (bin_ / nome).write_text(corpo)
        (bin_ / nome).chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "AKS_NAME": "aks",
        "AKS_RG": "rg",
        "LIMITE_S": "2",
        "GITHUB_STEP_SUMMARY": str(tmp_path / "resumo.md"),
        "FAKE_IMAGEM": "acrx.azurecr.io/luza-users:abc1234",
        "FAKE_IP": "20.1.2.3",
        **fake,
    }
    return subprocess.run(  # noqa: S603
        ["bash", str(RAIZ / "scripts/verificar.sh"), "dev", "abc1234"],  # noqa: S607
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_sucesso_quando_flux_aplicou_rollout_ok_e_http_200(tmp_path):
    r = rodar(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK: dev publicado" in r.stdout
    assert "http://20.1.2.3/usuarios/" in (tmp_path / "resumo.md").read_text()
    assert "/usuarios/docs" in (tmp_path / "resumo.md").read_text()


def test_falha_se_o_flux_nao_aplica_a_tag_no_prazo(tmp_path):
    r = rodar(tmp_path, FAKE_IMAGEM="acrx.azurecr.io/luza-users:velha00")
    assert r.returncode != 0 and "não aplicou a tag" in r.stdout


def test_falha_se_o_rollout_nao_conclui(tmp_path):
    assert rodar(tmp_path, FAKE_ROLLOUT="1").returncode != 0


def test_falha_se_o_servico_nao_responde_200(tmp_path):
    r = rodar(tmp_path, FAKE_HTTP="503")
    assert r.returncode != 0 and "esperado 200" in r.stdout


def test_falha_se_o_service_nao_recebe_ip(tmp_path):
    r = rodar(tmp_path, FAKE_IP="")
    assert r.returncode != 0 and "ingress sem IP público" in r.stdout


def test_consulta_o_namespace_do_servico_no_ambiente(tmp_path):
    log = tmp_path / "kubectl.log"
    assert rodar(tmp_path, KUBECTL_LOG=str(log)).returncode == 0
    chamadas = log.read_text()
    assert "-n luza-users-dev get deploy" in chamadas and "-n luza-users-dev get ingress" in chamadas
    assert "-n dev " not in chamadas
