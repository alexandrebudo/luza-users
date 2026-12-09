# ADR-001: Persistir em SQLite num Azure Disk do AKS
Status: Aceito
Data: 2026-12-09
Autor: Martin (revisado por: Alexandre Budó)

## Contexto
O cadastro de usuários do Timesheet começa como solução de lab, no AKS do budo-lab, com volume baixo
(centenas a poucos milhares de registros, poucas escritas por dia). O pedido foi "bem simples". O lab ainda
não tem Key Vault com CSI driver, então qualquer banco gerenciado exigiria guardar senha sem um cofre.

## Decisão
Usar SQLite em arquivo (`/data/usuarios.db`), num PersistentVolumeClaim de 1 GiB (`managed-csi`, Azure Disk),
com WAL ligado, 1 réplica e `strategy: Recreate`. O acesso ao banco passa pela porta `RepositorioUsuarios`;
o SQLite é só um adaptador (`infraestrutura/repositorio_sqlite.py`).

## Alternativas consideradas
- **Azure SQL Database (serverless)**: robusto e com backup gerenciado, mas exige segredo de conexão sem cofre
  disponível e tem custo fixo mínimo maior. Fica como destino natural da evolução.
- **Azure Database for PostgreSQL Flexible Server**: mesmo motivo; custo mínimo maior que o lab justifica hoje.
- **Azure Table Storage**: barato, mas sem unicidade de CPF e e-mail nem consulta por filtros sem índice manual.

## Consequências
- Positivas: zero segredo, custo perto de zero, nada a operar além do disco.
- Negativas: uma única réplica (sem alta disponibilidade); deploy tem alguns segundos de indisponibilidade
  (Recreate); backup não é automático; o disco é apagado se o PVC sair do git.
- Passa a ser exigido: não escalar `replicas` acima de 1; não remover `pvc.yaml` sem exportar o CSV antes.
- Gatilhos para revisitar: necessidade de alta disponibilidade, mais de um serviço gravando, dados reais
  (LGPD exige backup e retenção), ou Key Vault disponível no cluster. A troca é só um novo adaptador da porta.

## Guardrails relacionados
ARQ-03, ARQ-05, RES-04, OPS-02 (sem ferramenta de migração por enquanto: o DDL é `CREATE IF NOT EXISTS`;
a primeira mudança de schema deve introduzir migrações versionadas).
