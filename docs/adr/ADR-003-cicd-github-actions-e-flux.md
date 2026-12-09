# ADR-003: CI/CD com GitHub Actions e GitOps (Flux) no próprio repositório
Status: Aceito
Data: 2026-12-09
Autor: Martin (revisado por: Alexandre Budó)

## Contexto
O luza-users roda no AKS do budo-lab, com Flux, seguindo a skill de deploy (o agente só mexe no git;
quem aplica no cluster é o Flux; prd só por PR com aprovação humana). O código está no GitHub; o padrão da
skill guarda os manifestos num repositório `gitops` no Azure Repos. Ligar os dois exigiria um PAT ou uma
service connection entre GitHub e Azure DevOps.

## Decisão
1. Os manifestos ficam neste repositório, em `gitops/`. O Flux lê `gitops/envs/dev` e `gitops/envs/hml` na
   branch `main` e `gitops/envs/prd` na branch `prd`, protegida (PR com 1 aprovação, sem force push).
2. O GitHub Actions autentica no Azure por OIDC (federated credentials por GitHub Environment `dev`, `hml`,
   `prd`). Nenhum segredo guardado. Papéis: AcrPush no ACR; Cluster User e RBAC Reader no AKS (só leitura).
3. Fluxo:
   - **CI** (todo push e PR): lint, teste de arquitetura, testes, E2E, imagem, lint de workflows e scripts.
   - **CD** (CI verde em main): constrói a imagem uma vez, tag = SHA curto, push no ACR, commit da tag em
     `gitops/envs/dev`, espera o Flux, verifica. Se a verificação falha, reverte o commit sozinho.
   - **Promover → hml** (manual): mesma tag de dev, mesmo ciclo, mesmo revert automático.
   - **Promover → prd** (manual): só a tag verificada em hml; abre PR de release para `prd` com o pacote
     (o que muda, evidência, versão anterior). Uma pessoa aprova e mescla.
   - **Verificar prd** (merge em prd): verifica; se falhar, orienta PR de revert (nunca automático em prd).
4. O arquivo de cada ambiente é sempre regenerado por `scripts/ambiente.py`, nunca editado com sed.

## Alternativas consideradas
- **Repositório `gitops` no Azure Repos (padrão da skill)**: separa permissões, mas exige credencial entre
  plataformas e dois lugares para olhar. Revisitar quando houver vários serviços da LUZA no mesmo cluster.
- **Push direto no cluster pelo Actions (`kubectl apply`)**: viola DEP-04 e perde o histórico no git.
- **Azure Container Apps**: mais simples, mas fora do padrão AKS do budo-lab (decisão do Alexandre).

## Consequências
- Positivas: um só lugar (código, manifestos, histórico de deploy); sem segredos; rollback é `git revert`.
- Negativas: o bot do Actions faz commits em `main` (por isso `main` não pode exigir PR enquanto for assim);
  um IP público por ambiente (custo); o Flux depende do repositório ser **público**.
- Se o repositório ficar privado: criar uma deploy key só de leitura e recriar as configurações do Flux com
  `--ssh-private-key-file` (o Alexandre gera e guarda a chave; o agente não vê).
- Gatilhos para revisitar: mais de um serviço no cluster (ingress único e repositório gitops central),
  dados reais (ADR-002), necessidade de proteger `main`.

## Guardrails relacionados
OPS-03, OPS-04 (rollout com verificação e revert; canary ainda não), OPS-05, SEC-01 e SEC-02 (OIDC e
privilégio mínimo), DEP-02, DEP-03, DEP-04, DEP-06, DEP-07, DEP-10 da skill de deploy.
