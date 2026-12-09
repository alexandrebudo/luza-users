# Relatório de execução — 2026-12-09

Veredito: **Aprovado com ressalvas** (pronto para dev/hml do lab; não pronto para dado real, ver ADR-002).

| Nível | Passou | Falhou | Ignorado |
|---|---|---|---|
| Unidade | 42 | 0 | 0 |
| Integração | 15 | 0 | 0 |
| API | 41 | 0 | 0 |
| E2E (3 execuções seguidas) | 5 | 0 | 0 |

Cobertura de linhas: 95%. Teste de arquitetura: 2 contratos mantidos, 0 quebrados. `ruff`: sem achados.
`pip-audit` nas dependências de execução: nenhuma vulnerabilidade conhecida.

## Defeitos encontrados e corrigidos nesta rodada
| ID | Severidade | Defeito | Teste que pega |
|---|---|---|---|
| DEF-01 | Média | E-mail com espaço no começo era recusado em vez de normalizado | `test_normaliza_nome_email_e_telefone` |
| DEF-02 | Baixa | Com matrícula, CPF e e-mail repetidos, o 409 apontava o e-mail em vez da matrícula | `test_matricula_repetida_tem_prioridade_quando_tudo_se_repete` |

## Lacunas
Build da imagem e smoke do container não rodaram localmente (sem Docker); ficam com o job `imagem` do CI.
Checklist manual M1 a M3 pendente até o primeiro deploy em hml.
