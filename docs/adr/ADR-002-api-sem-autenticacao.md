# ADR-002: Expor a API e a tela sem autenticação (exceção temporária)
Status: Aceito
Data: 2026-12-09
Autor: Martin (revisado por: Alexandre Budó)

## Contexto
O pedido foi explícito: "sem login, sem segurança, bem simples". O serviço guarda dados pessoais (CPF,
telefone, e-mail) e financeiros (custo/hora), sujeitos à LGPD. Hoje fica exposto por um Service
`LoadBalancer` com IP público.

## Decisão
Publicar sem autenticação **apenas no lab e apenas com dados fictícios**. Isso é uma exceção registrada às
regras DEVE SEC-02, SEC-03 e SEC-05.

## Alternativas consideradas
- **API key num cabeçalho** (custo baixo: um segredo e um middleware). Descartada só por escopo; é o primeiro
  passo quando houver dado real.
- **Microsoft Entra ID (OAuth2 client credentials para sistemas, login para pessoas)**: o caminho correto para
  produção na LUZA; maior esforço.
- **Service ClusterIP + ingress interno**: remove a exposição pública sem mexer no código.

## Consequências
- Qualquer pessoa com o IP lê, altera e exclui cadastros.
- Proibido carregar dados reais de colaboradores enquanto esta ADR estiver ativa.
- Gatilhos para revisitar (qualquer um): primeiro dado real, uso fora do lab, ou consumo por sistema de cliente.

## Guardrails relacionados
SEC-02, SEC-03, SEC-05 (exceção), LOG-04 (mantido: logs não carregam corpo de requisição).
