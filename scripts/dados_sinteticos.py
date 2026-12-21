#!/usr/bin/env python3
"""Gera 100 profissionais fictícios para o luza-users, com os cargos da grade METRO (LUZA).

Uso:
  dados_sinteticos.py gerar                 escreve dados/usuarios_sinteticos.json e .csv
  dados_sinteticos.py enviar <URL base>     cria os usuários pela API (pula os que já existem)

Tudo é inventado: nomes sorteados, CPFs só com dígitos verificadores válidos, e-mails no domínio
reservado .example e telefones 90000-xxxx. A semente é fixa: rodar de novo gera os mesmos dados.
"""

import csv
import json
import random
import sys
import unicodedata
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "dados"
SEMENTE = 20261220
HOJE = date(2026, 12, 20)

# (cargo conforme o anexo, função em projeto, senioridade, quantidade) por trilha
N = {"JR": "Júnior", "PL": "Pleno", "SR": "Sênior", "ESP": "Especialista", "G": "Gestor", "E": None}
GRADE = {
    "Agilidade": [
        ("Head Agilidade", "Head de Agilidade", "G", 1),
        ("Agile Coach SR", "Agile Coach", "SR", 1),
        ("Agile Coach PL", "Agile Coach", "PL", 1),
        ("Agile Master SR", "Agile Master", "SR", 1),
        ("Agile Master PL", "Agile Master", "PL", 1),
        ("Agile Master JR", "Agile Master", "JR", 1),
        ("Scrum Master SR", "Scrum Master", "SR", 1),
        ("Scrum Master PL", "Scrum Master", "PL", 2),
        ("Scrum Master JR", "Scrum Master", "JR", 1),
        ("Product Owner Especialista", "Product Owner", "ESP", 1),
        ("Product Owner SR", "Product Owner", "SR", 1),
        ("Product Owner PL", "Product Owner", "PL", 2),
        ("Product Owner JR", "Product Owner", "JR", 1),
        ("Estagiário", "Estagiário de Agilidade", "E", 1),
    ],
    "Experiência": [
        ("Head Experience", "Head de Experiência", "G", 1),
        ("UX Especialista", "UX Designer", "ESP", 1),
        ("UX SR", "UX Designer", "SR", 1),
        ("UX PL", "UX Designer", "PL", 1),
        ("UX JR", "UX Designer", "JR", 1),
        ("UI SR", "UI Designer", "SR", 1),
        ("UI PL", "UI Designer", "PL", 1),
        ("UI JR", "UI Designer", "JR", 1),
        ("UX Research SR", "UX Researcher", "SR", 1),
        ("UX Research PL", "UX Researcher", "PL", 1),
        ("Visual Designer", "Visual Designer", "PL", 1),
        ("Estagiário", "Estagiário de Design", "E", 1),
    ],
    "QA": [
        ("QA Chapter Lead", "Líder de QA", "G", 1),
        ("Analista de Testes Automatizador Especialista", "Automação de Testes", "ESP", 1),
        ("Analista de Testes Automatizador SR", "Automação de Testes", "SR", 2),
        ("Analista de Testes Automatizador PL", "Automação de Testes", "PL", 2),
        ("Analista de Testes Automatizador JR", "Automação de Testes", "JR", 1),
        ("Analista de Testes Especialista", "Testes Funcionais", "ESP", 1),
        ("Analista de Testes SR", "Testes Funcionais", "SR", 1),
        ("Analista de Testes PL", "Testes Funcionais", "PL", 2),
        ("Analista de Testes JR", "Testes Funcionais", "JR", 2),
        ("Especialista Pentester", "Pentester", "ESP", 1),
        ("Estagiário", "Estagiário de QA", "E", 1),
    ],
    "Arquitetura": [
        ("Head Arquitetura", "Head de Arquitetura", "G", 1),
        ("Arquiteto de Soluções SR", "Arquiteto de Soluções", "SR", 2),
        ("Arquiteto de Soluções PL", "Arquiteto de Soluções", "PL", 1),
        ("Arquiteto de Soluções JR", "Arquiteto de Soluções", "JR", 1),
        ("Analista de Soluções SR", "Analista de Soluções", "SR", 1),
        ("Analista de Soluções PL", "Analista de Soluções", "PL", 2),
        ("Analista de Soluções JR", "Analista de Soluções", "JR", 1),
        ("Tech Lead", "Tech Lead", "G", 2),
    ],
    "Desenvolvimento": [
        ("Head DEV", "Head de Desenvolvimento", "G", 1),
        ("Coordenador de Sistemas", "Coordenador de Sistemas", "G", 1),
        ("Desenvolvedor Java Back End Especialista", "Desenvolvedor Back-end", "ESP", 1),
        ("Desenvolvedor Java Back End SR", "Desenvolvedor Back-end", "SR", 2),
        ("Desenvolvedor Java Back End PL", "Desenvolvedor Back-end", "PL", 2),
        ("Desenvolvedor Java Back End JR", "Desenvolvedor Back-end", "JR", 2),
        ("Desenvolvedor .NET SR", "Desenvolvedor Back-end", "SR", 1),
        ("Desenvolvedor .NET PL", "Desenvolvedor Back-end", "PL", 1),
        ("Desenvolvedor .NET JR", "Desenvolvedor Back-end", "JR", 1),
        ("Desenvolvedor Node SR", "Desenvolvedor Back-end", "SR", 1),
        ("Desenvolvedor Node PL", "Desenvolvedor Back-end", "PL", 1),
        ("Desenvolvedor Back End Especialista", "Desenvolvedor Back-end", "ESP", 1),
        ("Desenvolvedor FrontEnd (React) Especialista", "Desenvolvedor Front-end", "ESP", 1),
        ("Desenvolvedor FrontEnd (React) SR", "Desenvolvedor Front-end", "SR", 2),
        ("Desenvolvedor FrontEnd (React) PL", "Desenvolvedor Front-end", "PL", 2),
        ("Desenvolvedor FrontEnd (React) JR", "Desenvolvedor Front-end", "JR", 2),
        ("Desenvolvedor Full Stack SR", "Desenvolvedor Full Stack", "SR", 2),
        ("Desenvolvedor Full Stack PL", "Desenvolvedor Full Stack", "PL", 1),
        ("Desenvolvedor Full Stack JR", "Desenvolvedor Full Stack", "JR", 1),
        ("Desenvolvedor Android SR", "Desenvolvedor Mobile", "SR", 1),
        ("Desenvolvedor Android PL", "Desenvolvedor Mobile", "PL", 1),
        ("Desenvolvedor IOS SR", "Desenvolvedor Mobile", "SR", 1),
        ("Desenvolvedor IOS PL", "Desenvolvedor Mobile", "PL", 1),
        ("Arquiteto Android Especialista", "Arquiteto Mobile", "ESP", 1),
        ("Analista DBA SR", "DBA", "SR", 1),
        ("Analista DBA PL", "DBA", "PL", 1),
        ("Analista ETL/ODI SR", "Engenheiro de Dados", "SR", 1),
        ("Analista ETL/ODI PL", "Engenheiro de Dados", "PL", 1),
        ("Analista Desenvolver RPA PL", "Desenvolvedor RPA", "PL", 1),
        ("Analista Integração OSB SR", "Analista de Integração", "SR", 1),
        ("Analista Middleware PL", "Analista de Integração", "PL", 1),
        ("Analista Sistemas SR", "Analista de Sistemas", "SR", 1),
        ("Analista Sistemas PL", "Analista de Sistemas", "PL", 1),
        ("Analista SEO PL", "Analista de SEO", "PL", 1),
        ("Analista de Suporte Técnico Líder", "Líder de Suporte", "G", 1),
        ("Analista de Suporte Técnico PL", "Suporte Técnico", "PL", 1),
        ("Analista de Suporte Técnico JR", "Suporte Técnico", "JR", 1),
        ("Estagiário", "Estagiário de Desenvolvimento", "E", 2),
    ],
}
CENTRO = {
    "Agilidade": "CC-1100",
    "Experiência": "CC-1200",
    "QA": "CC-1300",
    "Arquitetura": "CC-1400",
    "Desenvolvimento": "CC-1500",
}
# custo/hora (R$) por nível: (mínimo, máximo); venda = custo x margem
CUSTO = {"E": (12, 18), "JR": (35, 55), "PL": (60, 90), "SR": (95, 140), "ESP": (140, 190), "G": (170, 260)}
ANOS_CASA = {"E": (0, 1), "JR": (0, 2), "PL": (1, 5), "SR": (2, 9), "ESP": (3, 12), "G": (3, 14)}
NOMES_F = [
    "Ana",
    "Beatriz",
    "Camila",
    "Daniela",
    "Eduarda",
    "Fernanda",
    "Gabriela",
    "Helena",
    "Isabela",
    "Juliana",
    "Larissa",
    "Mariana",
    "Natália",
    "Patrícia",
    "Renata",
    "Sabrina",
    "Tatiane",
    "Vanessa",
    "Yasmin",
    "Letícia",
    "Aline",
    "Bruna",
    "Carolina",
    "Débora",
    "Priscila",
]
NOMES_M = [
    "André",
    "Bruno",
    "Caio",
    "Diego",
    "Eduardo",
    "Felipe",
    "Gustavo",
    "Henrique",
    "Igor",
    "João",
    "Leonardo",
    "Marcelo",
    "Nelson",
    "Otávio",
    "Paulo",
    "Rafael",
    "Sérgio",
    "Thiago",
    "Vinícius",
    "Wagner",
    "Lucas",
    "Mateus",
    "Rodrigo",
    "Fábio",
    "Renan",
]
SOBRENOMES = [
    "Almeida",
    "Barbosa",
    "Cardoso",
    "Dias",
    "Esteves",
    "Ferreira",
    "Gomes",
    "Lima",
    "Machado",
    "Nogueira",
    "Oliveira",
    "Pereira",
    "Queiroz",
    "Ribeiro",
    "Santos",
    "Teixeira",
    "Vieira",
    "Araújo",
    "Batista",
    "Campos",
    "Duarte",
    "Farias",
    "Moreira",
    "Rocha",
    "Souza",
    "Martins",
    "Carvalho",
    "Correia",
    "Pinto",
    "Monteiro",
]
LOCAIS = [
    ("São Paulo/SP", "11", 45),
    ("Belo Horizonte/MG", "31", 25),
    ("Campinas/SP", "19", 8),
    ("Curitiba/PR", "41", 7),
    ("Rio de Janeiro/RJ", "21", 6),
    ("Recife/PE", "81", 5),
    ("Florianópolis/SC", "48", 4),
]


def cpf_ficticio(rnd: random.Random) -> str:
    d = [rnd.randint(0, 9) for _ in range(9)]
    for n in (9, 10):
        d.append((sum(d[i] * (n + 1 - i) for i in range(n)) * 10) % 11 % 10)
    return "".join(map(str, d))


def sem_acento(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def gerar() -> list[dict]:
    rnd = random.Random(SEMENTE)
    vagas = [(dep, c, f, n) for dep, linhas in GRADE.items() for c, f, n, q in linhas for _ in range(q)]
    assert len(vagas) == 100, len(vagas)
    nomes, cpfs, pessoas = set(), set(), []
    for i, (dep, cargo, funcao, nivel) in enumerate(vagas, start=1):
        while True:
            nome = f"{rnd.choice(NOMES_F if rnd.random() < 0.45 else NOMES_M)} {rnd.choice(SOBRENOMES)} {rnd.choice(SOBRENOMES)}"
            p = nome.split()
            if nome not in nomes and p[1] != p[2] and (p[0], p[2]) not in {(x.split()[0], x.split()[2]) for x in nomes}:
                nomes.add(nome)
                break
        while (cpf := cpf_ficticio(rnd)) in cpfs or len(set(cpf)) == 1:
            pass
        cpfs.add(cpf)
        local, ddd, _ = rnd.choices(LOCAIS, weights=[x[2] for x in LOCAIS])[0]
        custo = round(rnd.uniform(*CUSTO[nivel]) * 2) / 2
        tipo = "Estágio" if nivel == "E" else rnd.choices(["CLT", "PJ", "Terceiro"], weights=[62, 33, 5])[0]
        lo, hi = ANOS_CASA[nivel]
        admissao = HOJE - timedelta(days=rnd.randint(lo * 365 + 20, hi * 365 + 300))
        status = (
            rnd.choices(["Ativo", "Afastado", "Inativo"], weights=[90, 4, 6])[0] if nivel not in ("G", "E") else "Ativo"
        )
        pessoas.append(
            {
                "matricula": f"LZ{1000 + i}",
                "nome_completo": nome,
                "cpf": cpf,
                "email": f"{sem_acento(p[0])}.{sem_acento(p[2])}@luza.example",
                "telefone": f"{ddd}90000{i:04d}",
                "cargo": cargo,
                "funcao": funcao,
                "senioridade": N[nivel],
                "departamento": dep,
                "centro_custo": CENTRO[dep],
                "gestor_matricula": None,
                "tipo_contratacao": tipo,
                "data_admissao": admissao.isoformat(),
                "data_desligamento": (
                    admissao + timedelta(days=rnd.randint(120, max(121, (HOJE - admissao).days)))
                ).isoformat()
                if status == "Inativo"
                else None,
                "jornada_semanal_horas": "30" if nivel == "E" else "40",
                "custo_hora": f"{custo:.2f}",
                "valor_hora_venda": f"{round(custo * rnd.uniform(1.7, 2.3)):.2f}",
                "localidade": local,
                "status": status,
            }
        )
    # hierarquia: quem lidera a trilha responde ao head; os demais ao líder da trilha (ou a um Tech Lead, em Arquitetura)
    for dep in GRADE:
        time = [x for x in pessoas if x["departamento"] == dep]
        head = time[0]
        lideres = [x for x in time[1:] if x["senioridade"] == "Gestor"]
        for x in time[1:]:
            x["gestor_matricula"] = (
                head["matricula"]
                if x in lideres or not lideres or dep != "Arquitetura"
                else lideres[int(x["matricula"][2:]) % len(lideres)]["matricula"]
            )
        if dep == "Desenvolvimento":
            suporte = next(x for x in time if x["cargo"] == "Analista de Suporte Técnico Líder")
            coord = next(x for x in time if x["cargo"] == "Coordenador de Sistemas")
            for x in time:
                if x["funcao"] == "Suporte Técnico":
                    x["gestor_matricula"] = suporte["matricula"]
                elif x["senioridade"] != "Gestor":
                    x["gestor_matricula"] = coord["matricula"]
    return pessoas


def gravar(pessoas: list[dict]) -> None:
    RAIZ.mkdir(exist_ok=True)
    (RAIZ / "usuarios_sinteticos.json").write_text(json.dumps(pessoas, ensure_ascii=False, indent=1) + "\n", "utf-8")
    with (RAIZ / "usuarios_sinteticos.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pessoas[0]), delimiter=";")
        w.writeheader()
        w.writerows({k: "" if v is None else v for k, v in x.items()} for x in pessoas)


def enviar(base: str, pessoas: list[dict]) -> int:
    if not base.startswith(("http://", "https://")):
        raise SystemExit("URL base deve começar com http:// ou https://")
    criados = existentes = falhas = 0
    for x in pessoas:
        req = urllib.request.Request(
            base.rstrip("/") + "/api/v1/usuarios",
            data=json.dumps(x).encode(),  # noqa: S310
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20):  # noqa: S310
                criados += 1
        except urllib.error.HTTPError as e:
            if e.code == 409:
                existentes += 1
            else:
                falhas += 1
                print(f"{x['matricula']}: HTTP {e.code} {e.read().decode()[:200]}", file=sys.stderr)
    print(f"criados={criados} já_existiam={existentes} falhas={falhas}")
    return 1 if falhas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["gerar"]:
        gravar(gerar())
    elif args[:1] == ["enviar"] and len(args) == 2:
        sys.exit(enviar(args[1], gerar()))
    else:
        print(__doc__)
        sys.exit(2)
