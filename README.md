# timesheet-usuarios

Cadastro de usuários do Timesheet (PSA) da LUZA: tela web e API REST para outros sistemas consumirem.
Python 3.12, FastAPI e SQLite num disco do AKS. **Sem autenticação: só para lab e com dados fictícios
([ADR-002](docs/adr/ADR-002-api-sem-autenticacao.md)).**

## Rodar local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
DB_PATH=./usuarios.db uvicorn timesheet_usuarios.principal:app --factory --port 8080
# tela: http://localhost:8080 · Swagger: http://localhost:8080/docs
```

## Testes

```bash
ruff check src tests && lint-imports       # análise estática e teste de arquitetura
pytest                                     # unidade, integração e API
python -m playwright install chromium-headless-shell && pytest -m e2e   # navegador
```

Plano, riscos e último relatório em [`docs/qualidade/`](docs/qualidade/).

## API para outros sistemas

Base `http://<IP>/api/v1`. Contrato em `/openapi.json`; gere clientes a partir dele.
Erros seguem a RFC 9457 (`application/problem+json`), com a lista `erros` de `{campo, motivo}` quando há validação.

| Método | Rota | Uso |
|---|---|---|
| GET | `/usuarios` | Lista. Filtros: `status`, `departamento`, `funcao`, `cargo`, `gestor_matricula`, `busca`, `atualizado_desde`. Paginação: `limite` (1–5000, padrão 500) e `offset`. Total no cabeçalho `X-Total-Count` |
| GET | `/usuarios/{matricula}` | Um usuário (404 se não existir) |
| GET | `/usuarios.csv` | CSV com `;` e UTF-8 com BOM (abre direto no Excel); aceita os mesmos filtros |
| POST | `/usuarios` | Cria (201 + `Location`). 409 com `campo` se matrícula, CPF ou e-mail repetidos; 422 se inválido |
| PUT | `/usuarios/{matricula}` | Altera. Envie a `versao` lida no GET; se outra pessoa alterou antes, 409 com `versao_atual` |
| DELETE | `/usuarios/{matricula}` | Exclui (204). Prefira `status=Inativo` para preservar o histórico de horas |

Sincronização incremental: guarde o horário da última leitura e consulte
`GET /usuarios?atualizado_desde=2026-12-09T18:00:00Z`. Valores em reais (`custo_hora`, `valor_hora_venda`)
trafegam como texto decimal (`"95.50"`) para não perder precisão. Envie `X-Correlation-Id` para rastrear
uma chamada nos logs.

### Campos
`matricula` · `nome_completo` · `cpf` · `email` · `telefone` · `cargo` (formal/RH) · `funcao` (papel em
projeto) · `senioridade` · `departamento` · `centro_custo` · `gestor_matricula` · `tipo_contratacao`
(CLT, PJ, Estágio, Temporário, Terceiro) · `data_admissao` · `data_desligamento` · `jornada_semanal_horas` ·
`custo_hora` · `valor_hora_venda` · `localidade` · `status` (Ativo, Inativo, Afastado) · `criado_em` ·
`atualizado_em` · `versao`. Regras em [SPEC-001](docs/specs/SPEC-001-cadastro-de-usuarios.md).

## Arquitetura

```
src/timesheet_usuarios/
  dominio/          entidade Usuario, value object Cpf, erros, porta RepositorioUsuarios
  aplicacao/        casos de uso (ServicoUsuarios) e porta Relogio
  infraestrutura/   adaptador SQLite, relógio do sistema, logs JSON
  api/              rotas, esquemas HTTP, Problem Details, tela estática
  principal.py      raiz de composição (única que conhece as implementações)
```

As dependências só apontam para dentro; o `lint-imports` quebra o CI se alguém violar.
Decisões em [`docs/adr/`](docs/adr/); revisão inicial em [`docs/revisao-arquitetura-v1.md`](docs/revisao-arquitetura-v1.md).

## Deploy no budo-lab (AKS + Flux)

Segue a skill `deploy-azure-aks-gitops`. Este repositório no GitHub é a fonte do código e do CI; o
deploy continua pelo Azure DevOps (`gitops` no projeto `harness`).

1. Build e push: `az acr build -r $ACR -t timesheet-usuarios:$(git rev-parse --short HEAD) .`
2. Copie `gitops/apps/timesheet-usuarios/` para o repositório `gitops` e inclua
   `../../apps/timesheet-usuarios/base` em `envs/<amb>/kustomization.yaml` (os arquivos de `gitops/envs/`
   aqui são modelo). Troque `<acr>` e `<sha>`.
3. Commit em `main` para dev e hml; prd só por PR na branch `prd`.
4. Verifique com `kubectl -n dev rollout status deploy/timesheet-usuarios` e `curl http://$IP/health/ready`.

Limites: 1 réplica e alguns segundos fora do ar a cada deploy ([ADR-001](docs/adr/ADR-001-sqlite-em-disco-do-aks.md)).
Não remova `pvc.yaml` do git sem exportar o CSV antes: o disco vai junto.

## Pendências
- Autenticação (API key ou Entra ID) e Service interno antes de qualquer dado real (ADR-002).
- OpenTelemetry, junto com a stack Grafana do harness.
- Migrações versionadas na primeira mudança de schema.
- Varredura da imagem (Trivy ou Microsoft Defender for Containers no ACR).
- Teste de contrato quando o primeiro sistema consumir a API.
