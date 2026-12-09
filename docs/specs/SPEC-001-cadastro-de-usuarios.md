# SPEC-001 — Cadastro de usuários do Timesheet

## Problema
O Timesheet (PSA) precisa de uma base única de colaboradores para apontamento de horas, custo e faturamento.
Outros sistemas (Timesheet, financeiro, alocação) precisam consumir essa lista.

## Escopo
- Tela web para cadastrar, buscar, alterar e excluir usuários.
- API REST pública (sem autenticação, ver ADR-002) para leitura e escrita por outros sistemas.
- Exportação em CSV.

Fora do escopo: login, perfis de acesso, histórico de alterações, integração com RH/folha.

## Regras de negócio
| ID | Regra |
|---|---|
| RN-01 | Matrícula é a chave: até 20 caracteres entre letras, números, `.`, `-` e `_`. Não muda depois de criada. |
| RN-02 | CPF válido (dígitos verificadores), único, gravado só com dígitos. |
| RN-03 | E-mail único, gravado em minúsculas. |
| RN-04 | Nome completo entre 3 e 150 caracteres; cargo e função obrigatórios. |
| RN-05 | Jornada semanal entre 0 e 60 horas. |
| RN-06 | Custo/hora e valor/hora de venda não negativos, com 2 casas decimais. |
| RN-07 | Data de desligamento não pode ser anterior à admissão. |
| RN-08 | Alteração exige a versão lida; se outra pessoa alterou antes, a alteração é recusada (409). |
| RN-09 | Para desligar alguém, prefira `status = Inativo`: excluir apaga o vínculo com as horas lançadas. |

## Contrato
OpenAPI gerado em `/openapi.json` (documentação interativa em `/docs`). Erros em RFC 9457 (Problem Details).

## Critérios de aceite
Cobertos pelos testes em `tests/` e listados em `docs/qualidade/plano-de-testes.md`.
