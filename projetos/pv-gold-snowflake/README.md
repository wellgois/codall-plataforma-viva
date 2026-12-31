# pv-gold-snowflake — camada gold da Plataforma Viva no Snowflake (free tier)
PASTA_PROJETO: /opt/plataforma-viva/projetos/pv-gold-snowflake
LIMITE: dbt run/test contra Snowflake nao executado (sem credenciais e sem dbt-snowflake no venv); equivalente entregue em scripts + aceite.sh - nenhum dashboard/.pbix/Power BI.

## Objetivo
Adicionar à Plataforma Viva uma **fase Snowflake**: os dois modelos gold que já
rodam em DuckDB local (`gold_operacao_diaria`, `gold_radar_demanda`) também são
materializados num warehouse Snowflake trial via **dbt Core**, com a mesma
semântica e um **teste de aceite** publicado aqui e no README do Codall.

Usa **dados reais** da Plataforma Viva — somente agregados (`dt`, `projeto`,
`origem`, `tecnologia`, contagens e percentuais). Nenhum dado pessoal
(professores, alunos, escolas, turmas) e nenhum CSV/XLSX é versionado nesta
pasta; tudo que existe aqui é código e documentação.

## Decisões
- **dbt Core + dbt-snowflake** (não dbt Cloud) — free tier do Snowflake dá 30
  dias de trial com warehouse `COMPUTE_WH` (X-Small, 1 crédito/h, auto-suspend 60s).
- **Sources separadas** (`stage_*`) e **models separados** (`gold_*`) no schema
  `GOLD`, para espelhar o padrão `bronze → silver → gold` que já existe em
  `/opt/plataforma-viva/transformacao`.
- **Carga de CSV anonimizado** (`scripts/carga_gold_snowflake.py`): exporta do
  DuckDB local e faz PUT+COPY no stage interno do Snowflake. Alternativa
  descartada: ler direto do DuckDB via dbt-duckdb (misturaria adapters).
- **Credenciais 100% em variáveis de ambiente** (`SNOWFLAKE_ACCOUNT`,
  `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_WAREHOUSE`,
  `SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA`, `SNOWFLAKE_ROLE`). Nada hardcoded,
  nada no repo.
- **Orquestração** na DAG `plataforma_viva_snowflake.py`
  (`dbt_build_local → carga_gold_snowflake → dbt_run_snowflake → dbt_test_snowflake`),
  espelhando o padrão do projeto irmão `pv-sqlserver-airflow`.
- **Sem tocar no app de origem** além do necessário: nenhum arquivo de
  `/opt/plataforma-viva/transformacao` foi alterado neste projeto — o dbt do
  Snowflake vive em `dbt/` dentro desta pasta, com `profiles.yml` próprio.

## Estrutura
```
pv-gold-snowflake/
├── README.md                        # este arquivo
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles/profiles.yml        # target snowflake (env vars)
│   ├── models/snowflake/
│   │   ├── sources.yml              # stage_gold_operacao_diaria, stage_gold_radar_demanda
│   │   ├── gold_operacao_diaria.sql
│   │   ├── gold_radar_demanda.sql
│   │   └── schema.yml               # testes genéricos (not_null)
│   └── tests/aceite_snowflake.sql   # teste singular (sem negativos, sem datas futuras)
├── scripts/
│   ├── carga_gold_snowflake.py      # DuckDB → CSV → PUT/COPY no Snowflake
│   └── aceite.sh                    # roda o aceite local (sem credencial também)
├── airflow/dags/
│   └── plataforma_viva_snowflake.py # DAG da fase Snowflake
└── evidence/                        # saída do último aceite (não contém dado pessoal)
```

## Teste de aceite
Rodar **sem credencial** (valida estrutura, YAML, Python, presença dos arquivos):
```bash
bash /opt/plataforma-viva/projetos/pv-gold-snowflake/scripts/aceite.sh
```

Rodar **com credencial** (executa dbt run + dbt test no Snowflake):
```bash
export SNOWFLAKE_ACCOUNT=...     # ex.: ab12345.us-east-1
export SNOWFLAKE_USER=...
export SNOWFLAKE_PASSWORD=...
export SNOWFLAKE_WAREHOUSE=COMPUTE_WH
export SNOWFLAKE_DATABASE=PLATAFORMA_VIVA
export SNOWFLAKE_SCHEMA=STAGE
bash /opt/plataforma-viva/projetos/pv-gold-snowflake/scripts/aceite.sh
```

Critérios de aceite (todos precisam PASS):
1. Os 7 arquivos dbt + 2 scripts + DAG + README existem.
2. `python3 -m py_compile` OK nos 2 scripts Python.
3. YAML de `dbt_project.yml`, `profiles.yml`, `sources.yml`, `schema.yml` válido.
4. `dbt run` materializa `GOLD.GOLD_OPERACAO_DIARIA` e `GOLD.GOLD_RADAR_DEMANDA`.
5. `dbt test` (not_null) passa nos 10 campos das 2 tabelas.
6. `dbt test` do teste singular `aceite_snowflake.sql` retorna 0 linhas
   (sem `eventos/vagas/vagas_com_tec < 0`, sem `dt > current_date()`).

## Limites
- **Snowflake trial exige credencial do usuário.** Neste ambiente não há
  `SNOWFLAKE_*` definido, então a execução real de `dbt run` / `dbt test` /
  `carga_gold_snowflake.py` não foi validada contra o warehouse. O script
  `aceite.sh` executa em modo "sem credencial" e cobre o resto (estrutura,
  YAML, Python). Para fechar o aceite contra o Snowflake, exporte as 7 variáveis
  acima e rode `bash scripts/aceite.sh`; o log vai para `evidence/` .
- **dbt-snowflake não está instalado no VPS** (`pip install dbt-snowflake` é
  necessário para o passo 4/5/6 acima). Não foi instalado aqui para não inflar
  o venv global do projetos `plataforma-viva` sem pedido explícito do usuário.
- **A camada `gold` no Snowflake é espelho** das gold locais do DuckDB —
  a fonte da verdade continua sendo `/opt/plataforma-viva/transformacao`. Não
  há CDC nem reload incremental neste escopo (carga full diária, `TRUNCATE`
  antes do `COPY`).
- **Sem dbt-docs publicado**, sem Power BI, sem `.pbix` e sem dashboard: a
  entrega é código + documentação + teste de aceite, conforme regra de
  honestidade do projeto.
- `dbt_build_local` na DAG assume que o venv `/opt/plataforma-viva/.venv` já
  tem dbt-duckdb e acesso a `plataforma.duckdb`; isso está conforme o ambiente
  atual, mas não foi alterado por este projeto.

## Como desfazer
```bash
mv /opt/plataforma-viva/projetos/pv-gold-snowflake \
   /root/_lixeira/$(date -u +%Y%m%d)/pv-gold-snowflake
```
Nenhum arquivo de `/opt/plataforma-viva/transformacao`, `/ai/codall` ou
qualquer container foi alterado por este projeto.

## Origem (projeto espelhado)
Espelha `/opt/plataforma-viva/transformacao` (adapter DuckDB, pasta de modelos
`models/gold/` com `gold_operacao_diaria` e `gold_radar_demanda`) e o padrao de
orquestracao do projeto irmao `pv-sqlserver-airflow` (`pv-gold-snowflake/scripts`
+ DAG dedicada). A fonte da verdade continua sendo `transformacao/`; esta pasta
apenas replica a fase gold num warehouse Snowflake trial.
