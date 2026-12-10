# ADR-004: Ingress compartilhado por ambiente e namespace por serviço
Status: Aceito (substitui a parte de exposição e namespaces do ADR-003)
Data: 2026-12-10
Autor: Martin (revisado por: Alexandre Budó)

## Contexto
O ADR-003 previa revisitar o desenho "quando houver vários serviços no mesmo cluster". Agora são três no
AKS do budo-lab: luza-timesheet (site), luza-users e LUZA-projetos. Do jeito anterior:
- cada serviço abria um IP público por ambiente (9 IPs pagos);
- todos criavam os namespaces `dev`, `hml` e `prd` em configurações separadas do Flux, com `prune` ligado,
  disputando o mesmo objeto.

## Decisão
1. Os três repositórios seguem o mesmo padrão (ADR-003): manifestos no próprio repositório, Flux lendo o
   GitHub, `main` para dev e hml, branch `prd` protegida para produção.
2. **Um IP por ambiente**: o add-on de roteamento de aplicações do AKS (NGINX gerenciado) com um controlador
   por ambiente, de classes `nginx-dev`, `nginx-hml` e `nginx-prd`. Os controladores são a "plataforma",
   versionada e provisionada no repositório luza-timesheet.
3. **Caminhos**: `/` → Timesheet, `/usuarios` → luza-users, `/projetos` → LUZA-projetos. O ingress tira o
   prefixo; o app recebe `UVICORN_ROOT_PATH=/usuarios` para o Swagger e a tela monta os caminhos a partir
   do endereço em que foi aberta. Funciona igual na raiz (desenvolvimento local) e sob o prefixo.
4. **Namespace por serviço e ambiente**: `luza-users-dev`, `luza-users-hml`, `luza-users-prd`. Cada
   configuração do Flux é dona só dos seus namespaces.
5. O Service do app passa a `ClusterIP`; só o controlador do ambiente tem IP público.

## Alternativas consideradas
- **Um IP por serviço** (como estava): 9 IPs e nenhum ganho para o lab.
- **Um único IP para todos os ambientes, com prefixo de ambiente** (`/dev/usuarios`): menos IPs, mas mistura
  produção e testes no mesmo ponto de entrada e complica os caminhos.
- **Subdomínios por serviço** (`usuarios.<ip>.nip.io`): evita prefixo nos apps, mas amarra os manifestos ao
  IP, que só existe depois do provisionamento.

## Consequências
- Ordem de provisionamento: plataforma (luza-timesheet) antes dos serviços.
- O namespace de cada ambiente mudou (`dev` → `luza-users-dev`). Como ainda não houve deploy, não há dado a
  migrar. Se já houvesse, o disco do namespace antigo precisaria ser copiado antes.
- Um problema no controlador de um ambiente derruba o acesso a todos os serviços daquele ambiente
  (produção isolada dos testes, porque cada ambiente tem o seu).
- A restrição por IP de origem, enquanto não há autenticação (ADR-002), fica no controlador do ambiente.

## Guardrails relacionados
DEP-02 e DEP-10 (custo), DEP-04 (só git; Flux aplica), API-01 (Swagger correto sob prefixo), OPS-05.
