# Codall Living Data Platform

[![ci](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/ci.yml/badge.svg)](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/ci.yml)
[![quickstart](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/quickstart.yml/badge.svg)](https://github.com/wellgois/codall-plataforma-viva/actions/workflows/quickstart.yml)

[Português](README.pt-BR.md) · [Live site](https://codall.site) · [Job market radar](https://codall.site/radar.html) · [Demo video](docs/media/demo.mp4)

A small lakehouse that runs every day on one low-cost server: Airflow, dbt, DuckDB, Redpanda, data contracts and a public dashboard.

> Personal project, built and operated by one person. Data volume is small by design.

## 1. Project Overview

The platform reads operational events and job-posting requirements from the database of Codall, the panel I use to run my own products. It validates the data, transforms it into bronze, silver and gold tables, and publishes only aggregates.

| Component | Status |
|---|---|
| Daily batch pipeline (Airflow + dbt + DuckDB) | Runs on the server |
| Event pipeline (Redpanda + 2-minute DAG) | Runs on the server |
| Contracts, monitor and privacy audit | Runs on the server and in CI |
| AWS, Azure and GCP modules (Terraform) | Tested on real accounts, then destroyed and recreated twice |
| Spark | Local job only, used to cross-check dbt |

## 2. Business Problem

- **Market:** which technologies do Brazilian data engineering jobs actually ask for, and how does that change over time?
- **Operations:** what is happening across my products each day, and does the pipeline fail without anyone noticing?

## 3. Technical Objectives

1. Run daily without manual work.
2. Make every step safe to run again.
3. Stop bad data before it reaches the gold tables.
4. Deliver an event to gold in under 2 minutes.
5. Never publish personal data.
6. Let anyone run the project from a clean machine.

## 4. Architecture

```mermaid
flowchart LR
  S[(Codall database<br/>SQLite, read-only)] -->|daily batch| E[Extractor]
  S -->|new events| P[Producer]
  P --> R[Redpanda]
  R --> C[Idempotent consumer]
  E --> L[(Landing: Parquet)]
  C --> L
  L --> V[Contract validation]
  V --> D[dbt + DuckDB<br/>bronze, silver, gold]
  D --> A[Privacy audit]
  A --> W[Public radar, CSV for BI]
  F[Airflow] -. orchestrates .-> V
  M[Monitor, every 5 min] -. checks .-> L
```

## 5. Technology Stack

| Layer | Technology |
|---|---|
| Language | Python, SQL, Bash |
| Orchestration | Apache Airflow 2.10 |
| Streaming | Redpanda (Kafka API) |
| Storage | Date-partitioned Parquet, DuckDB |
| Transformation | dbt (dbt-duckdb) |
| Cross-check | PySpark, local mode |
| Infrastructure | Docker Compose, Terraform (AWS, Azure, GCP) |
| BI | Power BI queries and DAX measures |
| CI | GitHub Actions |

RustFS (S3 API) also starts with the stack, but the pipeline currently reads Parquet from disk.

## 6. Data Flow

1. **Batch ingestion.** At 04:30 the extractor reads the last two days and rewrites each daily partition.
2. **Event ingestion.** A producer publishes new rows to `codall.eventos`. The consumer writes micro-batches of up to 200 events or 15 seconds.
3. **Validation.** Airflow checks columns, types, required fields and freshness against YAML contracts.
4. **Bronze.** Views over the landing files.
5. **Silver.** Free text becomes a standard technology name; events are deduplicated by `event_id`.
6. **Gold.** Three tables:

| Table | Grain | Use |
|---|---|---|
| `gold_radar_demanda` | day + technology | Share of jobs asking for it, with a 7-day average |
| `gold_operacao_diaria` | day + project + origin | Event volume |
| `stream_gold_eventos_minuto` | minute + project + origin + category | Near-real-time activity |

7. **Publishing.** The privacy audit runs first. If it fails, nothing is published.

## 7. Repository Structure

```text
ingestao/        extractor, producer, consumer, contract validator, synthetic data
contratos/       data contracts (YAML)
orquestracao/    Airflow DAGs
transformacao/   dbt project
spark/           PySpark job and comparison with dbt
confiabilidade/  monitor and privacy audit
infra/           Docker Compose, Terraform, operation scripts
nuvem/           publishing to AWS, Azure and GCP
powerbi/         Power BI queries and measures
vitrine/         public pages
docs/            decisions (ADRs), postmortems, costs, roadmap
```

## 8. Installation

Requirements: Docker with Compose v2 and about 4 GB of free memory.

```bash
git clone https://github.com/wellgois/codall-plataforma-viva
cd codall-plataforma-viva
```

## 9. Configuration

`quickstart.sh` creates `infra/.env` with random secrets. To configure it by hand, copy `infra/.env.example`:

| Variable | Purpose |
|---|---|
| `AIRFLOW_DB_PASSWORD` | Airflow metadata database |
| `AIRFLOW_FERNET_KEY`, `AIRFLOW_WEBSERVER_SECRET` | Airflow encryption and sessions |
| `AIRFLOW_ADMIN_PASSWORD` | Password for the `admin` user |
| `S3_ACCESS_KEY`, `S3_SECRET_KEY` | RustFS |
| `LANDING_HOST_DIR` | Landing folder on the host |

Copying gold to SQL Server is optional. That task exists only when `ingestao/.mssql.env` is present. The driver and the SQL Server service are not part of this Compose file.

## 10. Execution

**Full stack, with synthetic data:**

```bash
./quickstart.sh
```

Airflow opens at `http://127.0.0.1:8088`. To stop and clean up: `cd infra && docker compose down -v`.

**Without Docker (batch and Spark check):**

```bash
pip install duckdb pyarrow pyyaml dbt-duckdb "pyspark>=3.5,<4.1"   # Spark needs Java 17
python ingestao/sintetico.py /tmp/landing --dias 30
python ingestao/validar_contrato.py /tmp/landing contratos

export DUCKDB_PATH=/tmp/p.duckdb LANDING_DIR=/tmp/landing
(cd transformacao && dbt build --profiles-dir . --exclude tag:stream)

python spark/gold_radar_demanda.py /tmp/landing /tmp/spark_out --memoria 512m
python spark/conferir_com_dbt.py /tmp/p.duckdb /tmp/spark_out
```

## 11. Testing

- **dbt:** 11 tests on 9 models (8 batch, 3 streaming).
- **Spark vs. dbt:** the same table is built twice and compared in both directions. Any different row fails CI.
- **Streaming:** `infra/ops/fase3-teste.sh` measures latency, resends an event and replays the topic.
- **Terraform:** `fmt` and `validate` for all three clouds; the Azure upload also runs against the Azurite emulator.
- **CI:** secret scanning, forbidden files, privacy audit and the quickstart.

## 12. Data Quality

- Contracts check schema, nulls and a 36-hour freshness limit before any transformation.
- dbt checks uniqueness, accepted values, percentages from 0 to 100 and missing days.
- The monitor checks contracts, freshness, volume drops and the last DAG run every 5 minutes.

## 13. Security and Privacy

- The source database is opened read-only.
- The extractor does not read e-mails, IP addresses, commands, company names or job links.
- Job IDs become salted hashes. The public radar hides groups with fewer than 5 jobs.
- An audit blocks publishing if it finds an e-mail, phone, CPF, money amount, job link or unexpected field.
- Service ports are bound to `127.0.0.1`. Secrets stay out of Git, and CI scans for them.

## 14. Results

| Check | Result | Evidence |
|---|---|---|
| Consecutive daily runs | 4 successful runs, Nov 10–13, 2026 | [Roadmap](docs/ROADMAP.md) |
| Event to gold | 72 s (limit: 120 s) | [ADR 0003](docs/decisoes/0003-streaming-redpanda.md) |
| Resend and replay | 1 row kept, no duplicates | [ADR 0003](docs/decisoes/0003-streaming-redpanda.md) |
| Spark vs. dbt | 404 rows each, 0 different | [ADR 0008](docs/decisoes/0008-spark-conferido-contra-dbt.md) |
| AWS | 11 resources, 2 destroy/apply cycles, Athena query | [ADR 0005](docs/decisoes/0005-nuvem-minima-e-teste-simulado.md) |
| Azure | 8 resources, 2 cycles; data upload tested only on Azurite | [ADR 0009](docs/decisoes/0009-azure-espelho-da-fase-5.md) |
| GCP | BigQuery sandbox, 2 cycles, row counts checked | [ADR 0011](docs/decisoes/0011-gcp-bigquery-sandbox.md) |

The 404 rows come from 30 days of synthetic data.

## 15. Challenges

- **File format mismatch.** The host wrote Parquet with a newer pyarrow than Airflow could read. I pinned the host version. [Postmortem](docs/postmortems/2026-11-11-dag-pyarrow-numpy.md)
- **MinIO images were gone.** I replaced it with RustFS. [Postmortem](docs/postmortems/2026-11-11-minio-sem-imagem.md)
- **An optional step broke clean installs.** The SQL Server copy was a fixed task in the daily DAG, but a clean machine has no SQL Server. The task is now created only where credentials exist.
- **Spark was not needed for this volume.** DuckDB is simpler here, so Spark serves only as a cross-check.

**Known limits:** the consumer assumes a topic with one partition. Technology names are matched by keyword, so the radar is approximate. The SQL Server driver is not in the Airflow image.

## 16. Future Improvements

- [ ] Support topics with more than one partition.
- [ ] Add unit tests for the extractor and the consumer.
- [ ] Load gold into real Azure storage, not only the emulator.
- [ ] Add the SQL Server driver and service to Docker Compose.
- [ ] Test cross-version Parquet reading in CI.

---

**Author:** Wellington Gois · [LinkedIn](https://www.linkedin.com/in/wellingtongois) · [GitHub](https://github.com/wellgois) · MIT License

Built with AI coding assistants; the commit history shows their contributions.
