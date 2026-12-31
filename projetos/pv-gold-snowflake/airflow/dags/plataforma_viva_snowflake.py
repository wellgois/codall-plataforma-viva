"""
DAG: fase SNOWFLAKE da Plataforma Viva (roda depois do dbt_build local).

Fluxo:
  dbt_build_local  ->  carga_gold_snowflake  ->  dbt_run_snowflake  ->  dbt_test_snowflake

Credenciais SO via env vars / Connections do Airflow (nunca no DAG).
"""
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

DAG_ID = "plataforma_viva_snowflake"
PASTA_PROJ = "/opt/plataforma-viva/projetos/pv-gold-snowflake"
DBT_PROJ = f"{PASTA_PROJ}/dbt"

default_args = {
    "owner": "plataforma-viva",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id=DAG_ID,
    description="Carrega as gold da Plataforma Viva no Snowflake (free tier) e testa.",
    schedule_interval="0 6 * * *",  # 06:00 UTC = 03:00 UTC-3
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["plataforma-viva", "snowflake", "gold"],
) as dag:

    dbt_build_local = BashOperator(
        task_id="dbt_build_local",
        bash_command=(
            "cd /opt/plataforma-viva/transformacao && "
            "dbt build --exclude tag:stream"
        ),
    )

    carga_gold = BashOperator(
        task_id="carga_gold_snowflake",
        bash_command=(
            f"source /opt/plataforma-viva/.venv/bin/activate && "
            f"python3 {PASTA_PROJ}/scripts/carga_gold_snowflake.py"
        ),
    )

    dbt_run_snowflake = BashOperator(
        task_id="dbt_run_snowflake",
        bash_command=(
            f"cd {DBT_PROJ} && "
            "dbt run --profiles-dir ./profiles --target snowflake"
        ),
    )

    dbt_test_snowflake = BashOperator(
        task_id="dbt_test_snowflake",
        bash_command=(
            f"cd {DBT_PROJ} && "
            "dbt test --profiles-dir ./profiles --target snowflake"
        ),
    )

    dbt_build_local >> carga_gold >> dbt_run_snowflake >> dbt_test_snowflake
