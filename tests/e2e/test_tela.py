"""Fluxos críticos da tela no navegador (Playwright). Rodar com: pytest -m e2e"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

import pytest

from tests.apoio import CPF_VALIDO, CPF_VALIDO_2

pytestmark = pytest.mark.e2e
playwright = pytest.importorskip("playwright.sync_api")


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    porta = _porta_livre()
    env = {**os.environ, "DB_PATH": str(tmp_path_factory.mktemp("e2e") / "e2e.db"), "LOG_LEVEL": "WARNING"}
    proc = subprocess.Popen(  # noqa: S603
        [sys.executable, "-m", "uvicorn", "timesheet_usuarios.principal:app", "--factory", "--port", str(porta)],
        env=env,
    )
    url = f"http://127.0.0.1:{porta}"
    for _ in range(50):
        try:
            urllib.request.urlopen(url + "/health/ready", timeout=1)  # noqa: S310
            break
        except OSError:
            time.sleep(0.1)
    yield url
    proc.terminate()
    proc.wait(10)


@pytest.fixture
def pagina(base_url):
    with playwright.sync_playwright() as p:
        navegador = p.chromium.launch()
        pg = navegador.new_page()
        dialogos = []
        pg.on("dialog", lambda d: (dialogos.append(d.message), d.accept()))
        pg.dialogos = dialogos
        pg.goto(base_url)
        yield pg
        navegador.close()


def _preencher(pg, matricula, nome, cpf, email):
    pg.fill("input[name=matricula]", matricula)
    pg.fill("input[name=nome_completo]", nome)
    pg.fill("input[name=cpf]", cpf)
    pg.fill("input[name=email]", email)
    pg.fill("input[name=cargo]", "Analista")
    pg.fill("input[name=funcao]", "Desenvolvedor")


def test_cadastra_pela_tela_e_aparece_na_lista(pagina):
    _preencher(pagina, "E2E1", "Carla Mendes", CPF_VALIDO, "carla@luza.com.br")
    pagina.click("button[type=submit]")
    pagina.wait_for_selector("#msg.ok")
    assert pagina.locator("#lista tr[data-m=E2E1]").count() == 1
    assert pagina.locator("#tituloForm").inner_text() == "Editar Carla Mendes"


def test_erro_de_validacao_aparece_para_a_pessoa(pagina):
    _preencher(pagina, "E2E2", "Pedro Alves", "111.111.111-11", "pedro@luza.com.br")
    pagina.click("button[type=submit]")
    pagina.wait_for_selector("#msg.erro")
    assert "cpf" in pagina.locator("#msg").inner_text().lower()


def test_nome_com_html_nao_executa_script(pagina):
    _preencher(pagina, "E2E3", '<img src=x onerror="alert(1)">', CPF_VALIDO_2, "xss@luza.com.br")
    pagina.click("button[type=submit]")
    pagina.wait_for_selector("#msg.ok")
    pagina.reload()
    pagina.wait_for_selector("#lista tr[data-m=E2E3]")
    assert pagina.dialogos == []
    assert pagina.locator("#lista img").count() == 0


def test_edicao_concorrente_avisa_conflito(pagina, base_url):
    pagina.click("#lista tr[data-m=E2E1]")
    pagina.wait_for_selector("#tituloForm:has-text('Editar')")
    # outra pessoa altera o mesmo usuário pela API enquanto a tela está aberta
    with urllib.request.urlopen(f"{base_url}/api/v1/usuarios/E2E1") as r:  # noqa: S310
        atual = json.load(r)
    corpo = {k: v for k, v in atual.items() if k not in ("matricula", "criado_em", "atualizado_em")}
    req = urllib.request.Request(  # noqa: S310
        f"{base_url}/api/v1/usuarios/E2E1",
        method="PUT",
        headers={"Content-Type": "application/json"},
        data=json.dumps({**corpo, "cargo": "Alterado por outro"}).encode(),
    )
    with urllib.request.urlopen(req) as r:  # noqa: S310
        assert r.status == 200
    pagina.fill("input[name=cargo]", "Alterado pela tela")
    pagina.click("button[type=submit]")
    pagina.wait_for_selector("#msg.erro")
    assert "outra pessoa" in pagina.locator("#msg").inner_text()


def test_exclui_pela_tela(pagina):
    pagina.click("#lista tr[data-m=E2E3]")
    pagina.click("#excluir")
    pagina.wait_for_selector("#msg.ok")
    assert pagina.locator("#lista tr[data-m=E2E3]").count() == 0
    assert pagina.dialogos and "Excluir" in pagina.dialogos[-1]
