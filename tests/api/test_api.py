"""API HTTP de ponta a ponta no processo, com banco real temporário."""

import logging

import pytest
from fastapi.testclient import TestClient

from luza_users.principal import criar_app
from tests.apoio import CPF_VALIDO, CPF_VALIDO_2, RelogioFixo, corpo_api

URL = "/api/v1/usuarios"
PROBLEMA = "application/problem+json"


@pytest.fixture
def relogio():
    return RelogioFixo()


@pytest.fixture
def c(tmp_path, relogio):
    with TestClient(criar_app(str(tmp_path / "t.db"), relogio)) as cliente:
        yield cliente


def _alteracao(**mudancas):
    corpo = corpo_api(**mudancas)
    corpo.pop("matricula")
    return corpo


# --- caminho feliz -------------------------------------------------------------------------------


def test_cria_e_devolve_201_com_location_e_cpf_so_digitos(c):
    r = c.post(URL, json=corpo_api())
    assert r.status_code == 201, r.text
    assert r.headers["location"] == f"{URL}/1001"
    corpo = r.json()
    assert (corpo["cpf"], corpo["versao"], corpo["custo_hora"]) == ("52998224725", 1, "95.50")


def test_obter_por_matricula(c):
    c.post(URL, json=corpo_api())
    assert c.get(f"{URL}/1001").json()["nome_completo"] == "Maria da Silva"


def test_lista_com_filtro_e_total_no_cabecalho(c):
    c.post(URL, json=corpo_api())
    c.post(URL, json=corpo_api(matricula="1002", cpf=CPF_VALIDO_2, email="joao@luza.com.br", status="Inativo"))
    r = c.get(URL, params={"status": "Ativo"})
    assert [u["matricula"] for u in r.json()] == ["1001"]
    assert r.headers["x-total-count"] == "1"


def test_paginacao_mantem_total(c):
    c.post(URL, json=corpo_api())
    c.post(URL, json=corpo_api(matricula="1002", cpf=CPF_VALIDO_2, email="joao@luza.com.br"))
    r = c.get(URL, params={"limite": 1, "offset": 1})
    assert len(r.json()) == 1 and r.headers["x-total-count"] == "2"


def test_sincronizacao_incremental_por_atualizado_desde(c, relogio):
    c.post(URL, json=corpo_api())
    relogio.avancar(60)
    marco = relogio.agora().isoformat()
    c.post(URL, json=corpo_api(matricula="1002", cpf=CPF_VALIDO_2, email="joao@luza.com.br"))
    assert [u["matricula"] for u in c.get(URL, params={"atualizado_desde": marco}).json()] == ["1002"]


def test_alterar_com_versao_atual(c):
    c.post(URL, json=corpo_api())
    r = c.put(f"{URL}/1001", json={**_alteracao(cargo="Coordenadora"), "versao": 1})
    assert r.status_code == 200, r.text
    assert (r.json()["cargo"], r.json()["versao"]) == ("Coordenadora", 2)


def test_excluir(c):
    c.post(URL, json=corpo_api())
    assert c.delete(f"{URL}/1001").status_code == 204
    assert c.get(f"{URL}/1001").status_code == 404


def test_csv_abre_no_excel(c):
    c.post(URL, json=corpo_api(nome_completo="José Açaí"))
    r = c.get(f"{URL}.csv")
    assert r.headers["content-type"].startswith("text/csv")
    assert r.text.startswith("﻿matricula;nome_completo;cpf")
    assert "José Açaí" in r.text


def test_tela_e_contrato_openapi_publicados(c):
    assert "Cadastro de Usuários" in c.get("/").text
    caminhos = c.get("/openapi.json").json()["paths"]
    assert {URL, f"{URL}/{{matricula}}", f"{URL}.csv"} <= set(caminhos)


def test_health_live_e_ready(c):
    assert c.get("/health/live").status_code == 200
    assert c.get("/health/ready").status_code == 200


def test_correlation_id_ecoado(c):
    assert c.get(URL, headers={"X-Correlation-Id": "abc-123"}).headers["x-correlation-id"] == "abc-123"


# --- caminhos tristes ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mudanca", "campo", "esperado"),
    [
        ({"matricula": "1001"}, "matricula", 409),
        ({"matricula": "2002", "email": "outra@luza.com.br"}, "cpf", 409),
        ({"matricula": "2002", "cpf": CPF_VALIDO_2}, "email", 409),
    ],
)
def test_duplicados_devolvem_409_com_o_campo(c, mudanca, campo, esperado):
    c.post(URL, json=corpo_api())
    r = c.post(URL, json=corpo_api(**mudanca))
    assert r.status_code == esperado
    assert r.headers["content-type"] == PROBLEMA
    assert r.json()["campo"] == campo


@pytest.mark.parametrize(
    ("mudanca", "campo"),
    [
        ({"cpf": "111.111.111-11"}, "cpf"),
        ({"email": "sem-arroba"}, "email"),
        ({"matricula": "10/01"}, "matricula"),
        ({"jornada_semanal_horas": 80}, "jornada_semanal_horas"),
        ({"custo_hora": "-1"}, "custo_hora"),
        ({"custo_hora": "10.999"}, "custo_hora"),
        ({"tipo_contratacao": "Freela"}, "tipo_contratacao"),
        ({"data_admissao": "2026-02-30"}, "data_admissao"),
        ({"data_admissao": "2026-05-01", "data_desligamento": "2026-04-01"}, "data_desligamento"),
        ({"nome_completo": "x" * 151}, "nome_completo"),
        ({"campo_inventado": "x"}, "campo_inventado"),
    ],
)
def test_entrada_invalida_devolve_422_em_problem_details(c, mudanca, campo):
    r = c.post(URL, json=corpo_api(**mudanca))
    assert r.status_code == 422, r.text
    assert r.headers["content-type"] == PROBLEMA
    corpo = r.json()
    assert corpo["status"] == 422 and corpo["type"].endswith("dado-invalido")
    assert any(e["campo"] == campo for e in corpo["erros"]), corpo


def test_campo_obrigatorio_ausente(c):
    corpo = corpo_api()
    del corpo["cpf"]
    r = c.post(URL, json=corpo)
    assert r.status_code == 422 and r.json()["erros"][0]["campo"] == "cpf"


def test_json_malformado(c):
    r = c.post(URL, content="{nao é json", headers={"content-type": "application/json"})
    assert r.status_code == 422 and r.headers["content-type"] == PROBLEMA


def test_alterar_sem_versao_e_recusado(c):
    c.post(URL, json=corpo_api())
    r = c.put(f"{URL}/1001", json=_alteracao())
    assert r.status_code == 422 and any(e["campo"] == "versao" for e in r.json()["erros"])


def test_alteracao_concorrente_devolve_409_e_nao_sobrescreve(c):
    c.post(URL, json=corpo_api())
    assert c.put(f"{URL}/1001", json={**_alteracao(cargo="Primeira pessoa"), "versao": 1}).status_code == 200
    r = c.put(f"{URL}/1001", json={**_alteracao(cargo="Segunda pessoa"), "versao": 1})
    assert r.status_code == 409 and r.json()["versao_atual"] == 2
    assert c.get(f"{URL}/1001").json()["cargo"] == "Primeira pessoa"


def test_alterar_inexistente_404(c):
    assert c.put(f"{URL}/9999", json={**_alteracao(), "versao": 1}).status_code == 404


def test_excluir_inexistente_404_em_problem_details(c):
    r = c.delete(f"{URL}/9999")
    assert r.status_code == 404 and r.headers["content-type"] == PROBLEMA


@pytest.mark.parametrize(
    "params",
    [
        {"limite": 0},
        {"limite": 5001},
        {"offset": -1},
        {"status": "Demitido"},
        {"atualizado_desde": "ontem"},
        {"busca": "x" * 101},
    ],
)
def test_parametros_de_listagem_invalidos(c, params):
    assert c.get(URL, params=params).status_code == 422


def test_rota_inexistente_404_em_problem_details(c):
    r = c.get("/api/v1/nada")
    assert r.status_code == 404 and r.headers["content-type"] == PROBLEMA


def test_html_no_nome_e_devolvido_como_texto_sem_interpretar(c):
    nome = '<img src=x onerror="alert(1)">'
    c.post(URL, json=corpo_api(nome_completo=nome))
    r = c.get(f"{URL}/1001")
    assert r.json()["nome_completo"] == nome
    assert r.headers["content-type"] == "application/json"


def test_erro_interno_nao_vaza_detalhes(tmp_path, relogio):
    app = criar_app(str(tmp_path / "t.db"), relogio)

    @app.get("/explode")
    def explode():
        raise RuntimeError("segredo interno /etc/senha")

    with TestClient(app, raise_server_exceptions=False) as cliente:
        r = cliente.get("/explode")
    assert r.status_code == 500 and "segredo" not in r.text


# --- LGPD: logs sem dados pessoais (LOG-04) ------------------------------------------------------


def test_logs_nao_contem_cpf_email_nem_nome(c, caplog):
    caplog.set_level(logging.DEBUG)
    c.post(URL, json=corpo_api())
    c.post(URL, json=corpo_api(cpf="111.111.111-11"))
    c.get(URL, params={"busca": "maria"})
    texto = caplog.text + " ".join(str(r.__dict__) for r in caplog.records)
    for pii in ("52998224725", CPF_VALIDO, "maria@luza.com.br", "Maria da Silva"):
        assert pii not in texto


def test_swagger_atras_do_ingress_usa_o_prefixo(tmp_path):
    """Com root path /usuarios (UVICORN_ROOT_PATH no ingress), o Swagger busca /usuarios/openapi.json (ADR-004)."""
    from fastapi.testclient import TestClient

    from luza_users.principal import criar_app

    with TestClient(criar_app(str(tmp_path / "prefixo.db")), root_path="/usuarios") as c:
        r = c.get("/docs")
        assert r.status_code == 200 and "/usuarios/openapi.json" in r.text
        assert c.get("/api/v1/usuarios").status_code == 200


def test_tela_nao_usa_caminhos_absolutos():
    """A tela funciona na raiz e sob /usuarios: nenhum href, src ou fetch pode começar com "/"."""
    import re
    from pathlib import Path

    html = (Path(__file__).resolve().parents[2] / "src/luza_users/api/static/index.html").read_text()
    assert not re.findall(r"""(?:href|src)=["']/(?!/)""", html)
    assert not re.findall(r"""fetch\(\s*["'`]/""", html)
    assert "location.pathname" in html
