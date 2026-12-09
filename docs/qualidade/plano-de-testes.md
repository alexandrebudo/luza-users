# Plano de testes — timesheet-usuarios

Responsável: Uncle · Data: 2026-12-09

## Riscos, por prioridade
| # | Risco | Impacto | Onde é coberto |
|---|---|---|---|
| R1 | Dado pessoal vazando em log (LGPD) | Alto | API: `test_logs_nao_contem_cpf_email_nem_nome` |
| R2 | Duas pessoas editam o mesmo cadastro e uma perde a alteração | Alto | Unidade, integração, API e E2E (conflito de versão) |
| R3 | CPF ou e-mail duplicado (horas lançadas na pessoa errada) | Alto | Integração e API (409 com o campo) |
| R4 | Custo/hora com erro de arredondamento | Alto | Unidade (Decimal) e API (mais de 2 casas = 422) |
| R5 | Script injetado pelo nome e executado na tela | Médio | API e E2E (`test_nome_com_html_nao_executa_script`) |
| R6 | Busca usada para injeção de SQL | Médio | Integração (`test_busca_trata_entrada_maliciosa_como_texto`) |
| R7 | Erro interno revelando detalhes | Médio | API (`test_erro_interno_nao_vaza_detalhes`) |
| R8 | Dado perdido em restart | Médio | Integração (reabertura do banco); no cluster: checklist manual M2 |
| R9 | Contrato da API muda e quebra consumidores | Médio | API (rotas no OpenAPI); contrato formal pendente |

## Níveis
| Nível | Pasta | O que cobre | Roda no CI |
|---|---|---|---|
| Unidade | `tests/unit` | CPF, invariantes da entidade, casos de uso (relógio fixo, repositório em memória) | Sim |
| Integração | `tests/integracao` | Adaptador contra SQLite real em arquivo temporário | Sim |
| API | `tests/api` | HTTP no processo: caminho feliz, 4xx, Problem Details, logs | Sim |
| E2E | `tests/e2e` | Navegador (Playwright): cadastro, validação, XSS, conflito, exclusão | Sim (job separado) |

## Checklist manual (cluster, a cada release em hml)
- M1: `/health/ready` responde 200 pelo IP do Service.
- M2: cadastrar um usuário, `kubectl rollout restart` (via git, pelo Flux), e o usuário continua lá.
- M3: exportar CSV e abrir no Excel: acentos corretos e colunas separadas.

## Lacunas conhecidas
- Sem autenticação para testar (ADR-002): o checklist de sessão, cookies e OAuth não se aplica ainda.
- Sem teste de contrato com consumidores (TST-04): entra quando o primeiro sistema consumir a API.
- Sem teste de carga: volume esperado é baixo; revisitar junto com o ADR-001.
- Cabeçalhos de segurança (CSP, nosniff, frame-ancestors) não configurados: recomendado antes de dado real.

## Critérios de saída
Todos os testes do CI verdes, nenhum defeito alto aberto, checklist manual M1 a M3 executado por uma pessoa.
