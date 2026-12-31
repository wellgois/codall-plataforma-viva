# Codall: Plataforma Viva em Dados

[![ci](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/ci.yml/badge.svg)](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/ci.yml)
[![quickstart](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/quickstart.yml/badge.svg)](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/quickstart.yml)

[English](README.md) · [Site no ar](https://codall.site) · [Radar de vagas](https://codall.site/radar.html) · [Vídeo de demonstração](docs/media/demo.mp4)

Um lakehouse pequeno que roda todos os dias em um servidor de baixo custo: Airflow, dbt, DuckDB, Redpanda, contratos de dados e painel público.

> Projeto pessoal, construído e operado por uma pessoa. O volume de dados é pequeno por decisão de projeto.

## 1. Visão geral

A plataforma lê eventos operacionais e requisitos de vagas do banco do Codall, o painel que uso para operar meus próprios produtos. Ela valida os dados, transforma em tabelas bronze, silver e gold e publica somente agregados.

| Componente | Situação |
|---|---|
| Pipeline diário em lote (Airflow + dbt + DuckDB) | Roda no servidor |
| Pipeline de eventos (Redpanda + DAG a cada 2 minutos) | Roda no servidor |
| Contratos, monitor e auditoria de privacidade | Rodam no servidor e no CI |
| Módulos AWS, Azure e GCP (Terraform) | Testados em contas reais, destruídos e recriados duas vezes |
| Spark | Somente job local, usado para conferir o dbt |

## 2. Problema de negócio

- **Mercado:** quais tecnologias as vagas brasileiras de Engenharia de Dados realmente pedem, e como isso muda com o tempo?
- **Operação:** o que acontece nos meus produtos a cada dia, e o pipeline pode falhar sem ninguém perceber?

## 3. Objetivos técnicos

1. Rodar todos os dias sem trabalho manual.
2. Permitir que cada etapa seja reexecutada com segurança.
3. Barrar dados ruins antes que cheguem às tabelas gold.
4. Levar um evento até o gold em menos de 2 minutos.
5. Nunca publicar dados pessoais.
6. Permitir que qualquer pessoa rode o projeto em uma máquina limpa.

## 4. Arquitetura

```mermaid
flowchart LR
  S[(Banco do Codall<br/>SQLite, somente leitura)] -->|lote diário| E[Extrator]
  S -->|eventos novos| P[Produtor]
  P --> R[Redpanda]
  R --> C[Consumidor idempotente]
  E --> L[(Landing: Parquet)]
  C --> L
  L --> V[Validação de contratos]
  V --> D[dbt + DuckDB<br/>bronze, silver, gold]
  D --> A[Auditoria de privacidade]
  A --> W[Radar público, CSV para BI]
  F[Airflow] -. orquestra .-> V
  M[Monitor, a cada 5 min] -. verifica .-> L
```

## 5. Tecnologias

| Camada | Tecnologia |
|---|---|
| Linguagem | Python, SQL, Bash |
| Orquestração | Apache Airflow 2.10 |
| Streaming | Redpanda (API Kafka) |
| Armazenamento | Parquet particionado por data, DuckDB |
| Transformação | dbt (dbt-duckdb) |
| Conferência | PySpark em modo local |
| Infraestrutura | Docker Compose, Terraform (AWS, Azure, GCP) |
| BI | Consultas e medidas DAX para Power BI |
| CI | GitHub Actions |

O RustFS (API S3) também sobe com a stack, mas hoje o pipeline lê o Parquet direto do disco.

## 6. Fluxo de dados

1. **Ingestão em lote.** Às 04:30, o extrator lê os dois últimos dias e regrava cada partição diária.
2. **Ingestão de eventos.** Um produtor publica as linhas novas em `codall.eventos`. O consumidor grava micro-lotes de até 200 eventos ou 15 segundos.
3. **Validação.** O Airflow confere colunas, tipos, campos obrigatórios e atualidade com base em contratos YAML.
4. **Bronze.** Views sobre os arquivos da landing.
5. **Silver.** O texto livre vira um nome padrão de tecnologia; os eventos são deduplicados por `event_id`.
6. **Gold.** Três tabelas:

| Tabela | Grão | Uso |
|---|---|---|
| `gold_radar_demanda` | dia + tecnologia | Percentual de vagas que a pedem, com média de 7 dias |
| `gold_operacao_diaria` | dia + projeto + origem | Volume de eventos |
| `stream_gold_eventos_minuto` | minuto + projeto + origem + categoria | Atividade quase em tempo real |

7. **Publicação.** A auditoria de privacidade roda antes. Se ela falhar, nada é publicado.

## 7. Estrutura do repositório

```text
ingestao/        extrator, produtor, consumidor, validador de contratos, dados sintéticos
contratos/       contratos de dados (YAML)
orquestracao/    DAGs do Airflow
transformacao/   projeto dbt
spark/           job PySpark e comparação com o dbt
confiabilidade/  monitor e auditoria de privacidade
infra/           Docker Compose, Terraform, scripts de operação
nuvem/           publicação em AWS, Azure e GCP
powerbi/         consultas e medidas para Power BI
vitrine/         páginas públicas
docs/            decisões (ADRs), postmortems, custos, roteiro
```

## 8. Instalação

Requisitos: Docker com Compose v2 e cerca de 4 GB de memória livre.

```bash
git clone https://github.com/wellgois/codall-plataforma-viva
cd codall-plataforma-viva
```

## 9. Configuração

O `quickstart.sh` cria o `infra/.env` com segredos aleatórios. Para configurar à mão, copie o `infra/.env.example`:

| Variável | Finalidade |
|---|---|
| `AIRFLOW_DB_PASSWORD` | Banco de metadados do Airflow |
| `AIRFLOW_FERNET_KEY`, `AIRFLOW_WEBSERVER_SECRET` | Criptografia e sessões do Airflow |
| `AIRFLOW_ADMIN_PASSWORD` | Senha do usuário `admin` |
| `S3_ACCESS_KEY`, `S3_SECRET_KEY` | RustFS |
| `LANDING_HOST_DIR` | Pasta landing no host |

A cópia do gold para o SQL Server é opcional. Essa tarefa só existe quando há o arquivo `ingestao/.mssql.env`. O driver e o serviço SQL Server não fazem parte deste Compose.

## 10. Execução

**Stack completa, com dados sintéticos:**

```bash
./quickstart.sh
```

O Airflow abre em `http://127.0.0.1:8088`. Para desligar e limpar: `cd infra && docker compose down -v`.

**Sem Docker (lote e conferência com Spark):**

```bash
pip install duckdb pyarrow pyyaml dbt-duckdb "pyspark>=3.5,<4.1"   # o Spark precisa do Java 17
python ingestao/sintetico.py /tmp/landing --dias 30
python ingestao/validar_contrato.py /tmp/landing contratos

export DUCKDB_PATH=/tmp/p.duckdb LANDING_DIR=/tmp/landing
(cd transformacao && dbt build --profiles-dir . --exclude tag:stream)

python spark/gold_radar_demanda.py /tmp/landing /tmp/spark_out --memoria 512m
python spark/conferir_com_dbt.py /tmp/p.duckdb /tmp/spark_out
```

## 11. Testes

- **dbt:** 11 testes em 9 modelos (8 do lote, 3 do streaming).
- **Spark x dbt:** a mesma tabela é construída duas vezes e comparada nos dois sentidos. Qualquer linha diferente reprova o CI.
- **Streaming:** o `infra/ops/fase3-teste.sh` mede a latência, reenvia um evento e reprocessa o tópico.
- **Terraform:** `fmt` e `validate` nas três nuvens; o envio ao Azure também roda no emulador Azurite.
- **CI:** varredura de segredos, arquivos proibidos, auditoria de privacidade e quickstart.

## 12. Qualidade de dados

- Os contratos verificam esquema, nulos e limite de 36 horas de atualidade antes de qualquer transformação.
- O dbt verifica unicidade, valores aceitos, percentuais de 0 a 100 e dias faltando.
- O monitor verifica contratos, atualidade, quedas de volume e a última execução da DAG a cada 5 minutos.

## 13. Segurança e privacidade

- O banco de origem é aberto somente para leitura.
- O extrator não lê e-mails, endereços IP, comandos, nomes de empresas nem links de vagas.
- Os IDs das vagas viram hashes com salt. O radar público oculta grupos com menos de 5 vagas.
- Uma auditoria bloqueia a publicação se encontrar e-mail, telefone, CPF, valor em dinheiro, link de vaga ou campo inesperado.
- As portas dos serviços ficam presas a `127.0.0.1`. Os segredos ficam fora do Git, e o CI procura vazamentos.

## 14. Resultados

| Verificação | Resultado | Evidência |
|---|---|---|
| Execuções diárias seguidas | 4 com sucesso, de 10 a 13/11/2026 | [Roteiro](docs/ROADMAP.md) |
| Do evento ao gold | 72 s (limite: 120 s) | [ADR 0003](docs/decisoes/0003-streaming-redpanda.md) |
| Reenvio e reprocessamento | 1 linha mantida, sem duplicar | [ADR 0003](docs/decisoes/0003-streaming-redpanda.md) |
| Spark x dbt | 404 linhas em cada, 0 diferente | [ADR 0008](docs/decisoes/0008-spark-conferido-contra-dbt.md) |
| AWS | 11 recursos, 2 ciclos destroy/apply, consulta no Athena | [ADR 0005](docs/decisoes/0005-nuvem-minima-e-teste-simulado.md) |
| Azure | 8 recursos, 2 ciclos; envio de dados testado só no Azurite | [ADR 0009](docs/decisoes/0009-azure-espelho-da-fase-5.md) |
| GCP | BigQuery sandbox, 2 ciclos, contagem de linhas conferida | [ADR 0011](docs/decisoes/0011-gcp-bigquery-sandbox.md) |

As 404 linhas vêm de 30 dias de dados sintéticos.

## 15. Desafios

- **Formato de arquivo incompatível.** O host gravava Parquet com um pyarrow mais novo do que o Airflow conseguia ler. Fixei a versão do host. [Postmortem](docs/postmortems/2026-11-11-dag-pyarrow-numpy.md)
- **As imagens do MinIO deixaram de existir.** Troquei por RustFS. [Postmortem](docs/postmortems/2026-11-11-minio-sem-imagem.md)
- **Uma etapa opcional quebrava instalações limpas.** A cópia para o SQL Server era tarefa fixa da DAG diária, mas uma máquina limpa não tem SQL Server. Agora a tarefa só é criada onde há credencial.
- **O Spark não era necessário para este volume.** O DuckDB é mais simples aqui, então o Spark serve só como conferência.

**Limites conhecidos:** o consumidor supõe um tópico com uma única partição. As tecnologias são identificadas por palavra-chave, então o radar é aproximado. O driver do SQL Server não está na imagem do Airflow.

## 16. Melhorias futuras

- [ ] Suportar tópicos com mais de uma partição.
- [ ] Criar testes unitários para o extrator e o consumidor.
- [ ] Carregar o gold em armazenamento Azure real, não só no emulador.
- [ ] Incluir o driver e o serviço SQL Server no Docker Compose.
- [ ] Testar no CI a leitura de Parquet entre versões diferentes.

---

**Autor:** Wellington Gois · [LinkedIn](https://www.linkedin.com/in/wellingtongois) · [GitHub](https://github.com/wellgois) · Licença MIT

Construído com assistentes de IA para código; o histórico de commits mostra as contribuições deles.
