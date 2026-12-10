# Operação: deploy do luza-users no Azure (AKS + Flux)

Decisão e motivos em [ADR-003](../adr/ADR-003-cicd-github-actions-e-flux.md).

```
push em main ─► CI ─► CD: imagem no ACR ─► commit em gitops/envs/dev ─► Flux ─► dev ─► verificação
                                                                                 └─ falhou: revert automático
Actions ▸ Promover ▸ hml ─► commit em gitops/envs/hml ─► Flux ─► hml ─► verificação (revert se falhar)
Actions ▸ Promover ▸ prd ─► PR de release para a branch prd ─► você aprova e mescla ─► Flux ─► prd
                                                                         └─► Verificar prd
```

## 1. Provisionar (uma vez)

Na sua máquina, com `az login` e `gh auth login` feitos:

```bash
git clone https://github.com/alexandrebudo/luza-users && cd luza-users
./infra/provisionar.sh
```

O script mostra o plano com os custos e só segue se você digitar `sim`. Ele reaproveita o que já existir
(grupo `rg-budo-lab-shared`, ACR, AKS `aks-budo-lab`, extensão do Flux) e cria:

| Item | Para quê |
|---|---|
| 3 configurações do Flux (`luza-users-dev`, `-hml`, `-prd`) | Ler `gitops/envs/<amb>` deste repositório a cada 1 min |
| Branch `prd` com proteção (1 aprovação) | Produção só por PR |
| App `gh-luza-users` com OIDC (sem segredo) | Login do Actions no Azure; AcrPush no ACR, leitura no AKS |
| Variáveis do repositório | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `ACR_NAME`, `AKS_NAME`, `AKS_RG` |

## 2. Publicar em dev

Automático a cada push em `main` com CI verde. Para forçar: Actions ▸ **CD** ▸ Run workflow.
O resumo da execução traz o endereço do site e da API.

## 3. Promover para hml

Actions ▸ **Promover** ▸ destino `hml` (tag vazia = a versão de dev).

## 4. Promover para prd

Actions ▸ **Promover** ▸ destino `prd`. O workflow abre o PR `release(luza-users): prd -> <tag>` com o pacote
de release. Revise, aprove e mescle. O workflow **Verificar prd** roda em seguida.

## Endereços

Cada ambiente tem **um IP público compartilhado** pelos serviços da LUZA (ingress `nginx-<amb>`, ADR-004).
O luza-users fica em `/usuarios`, o Timesheet em `/` e o cadastro de projetos em `/projetos`.
O endereço aparece no resumo do workflow. Também dá para ver com:

```bash
az aks get-credentials -g rg-budo-lab-shared -n aks-budo-lab
kubectl -n luza-users-dev get ingress luza-users   # ADDRESS → http://<ip>/usuarios/ (tela),
                                                   # /usuarios/docs (Swagger), /usuarios/api/v1/usuarios
```

**Pré-requisito:** a plataforma de ingress do budo-lab (controladores `nginx-dev`, `nginx-hml`, `nginx-prd`)
é provisionada pelo repositório `luza-timesheet` (`infra/provisionar-plataforma.sh`). Sem ela, o ingress fica
sem IP e a verificação falha com "ingress sem IP público".

## Rollback

| Onde | Como |
|---|---|
| dev, hml | Automático se a verificação falhar. Manual: Promover ▸ hml com a tag anterior, ou `git revert` do commit `deploy(...)` |
| prd | PR de revert do último merge em `prd`, com aprovação. Nunca force push |

## Custos (DEP-10)

O AKS cobra enquanto estiver ligado, e cada ambiente tem um IP público (compartilhado entre os serviços).
Fim do dia: `az aks stop -g rg-budo-lab-shared -n aks-budo-lab`. Retomar: `az aks start ...`
(depois de ligar, o Flux reaplica sozinho; os dados ficam no disco).

## Checklist manual por release em hml (Uncle)

- [ ] M1: a tela abre em `http://<ip>/usuarios/` e o Swagger em `/usuarios/docs` lista as rotas
- [ ] M2: cadastrar um usuário, `az aks stop` e `az aks start`, e o usuário continua lá
- [ ] M3: exportar CSV e abrir no Excel com acentos corretos

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| CD falha no `azure/login` | Variáveis ausentes ou credencial federada sem o environment | Rodar `infra/provisionar.sh` de novo |
| "o Flux não aplicou a tag a tempo" | Flux com erro ou AKS parado | `az k8s-configuration flux show -g rg-budo-lab-shared -c aks-budo-lab -t managedClusters -n luza-users-dev` |
| Pod em `ImagePullBackOff` | AKS sem acesso ao ACR | `az aks update -g rg-budo-lab-shared -n aks-budo-lab --attach-acr <acr>` |
| PR de prd não abriu | Actions sem permissão de abrir PR | O link para abrir à mão está no resumo da execução |
