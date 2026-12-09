# Revisão de arquitetura da v1.0 (protótipo)

Revisor: Martin · Data: 2026-12-09
Veredito da v1.0: **Requer mudanças**. Todas as correções abaixo entraram na v1.1, exceto onde indicado.

- **[BLOQUEANTE] ARQ-01/03/04 — Handlers falavam direto com o SQLite.**
  Correção: camadas `dominio`, `aplicacao`, `infraestrutura`, `api` e raiz de composição em `principal.py`.
- **[BLOQUEANTE] ARQ-07 — Sem teste de arquitetura.** Correção: contratos do import-linter no `pyproject.toml`.
- **[BLOQUEANTE] CC-06 — Custo/hora e valor/hora em `float`.** Correção: `Decimal`, gravado como texto.
- **[BLOQUEANTE] TXD-04 — Última gravação vencia em silêncio.** Correção: campo `versao` e lock otimista (409).
- **[IMPORTANTE] API-02 — Erros fora de padrão.** Correção: Problem Details em todos os erros.
- **[IMPORTANTE] API-04 — Modelo da API era o próprio registro do banco.** Correção: esquemas separados.
- **[IMPORTANTE] CC-04/CC-05 — Validação só no pydantic; CPF como string.** Correção: value object `Cpf` e
  invariantes na entidade.
- **[IMPORTANTE] DI-04 — Relógio fixo no código.** Correção: porta `Relogio`, injetada.
- **[IMPORTANTE] LOG-01/LOG-04 — Sem logs estruturados.** Correção: JSON em stdout, sem corpo de requisição.
- **[IMPORTANTE] RES-04/RES-06 — Um só health check; sem encerramento gracioso configurado.** Correção:
  `/health/live` e `/health/ready`, `preStop` e `--timeout-graceful-shutdown`.
- **[IMPORTANTE] OPS-03 — Sem pipeline.** Correção: GitHub Actions com lint, arquitetura, testes, E2E,
  vulnerabilidades e build de imagem.
- **[EXCEÇÃO] SEC-02/03/05 — Sem autenticação.** Aceito em ADR-002, só para lab e dados fictícios.
- **[EXCEÇÃO] TXD-03 — Sem Idempotency-Key.** A matrícula é chave natural: repetir o POST devolve 409 e o
  cliente consulta com GET. Revisitar se surgir cadastro sem matrícula definida pelo cliente.
- **[PENDENTE] LOG-03 — OpenTelemetry.** Entra junto com a stack Grafana + OTel do harness (ADR-001 do harness).
- **[PENDENTE] OPS-01 — IaC.** O provisionamento do lab segue a skill de deploy (az CLI); Terraform/Bicep depois.

O que está bem feito: domínio pequeno e expressivo; adaptador trocável sem tocar no resto (ADR-001);
contrato OpenAPI gerado do código.
