#!/usr/bin/env python3
"""
Carga da camada gold da Plataforma Viva (DuckDB local) para o Snowflake trial.

Fluxo:
  1. Le os dois modelos gold do DuckDB local (var DUCKDB_PATH, default
     /opt/plataforma-viva/transformacao/plataforma.duckdb).
  2. Salva CSV temporario anonimizado (so agregados por dt/projeto/origem e
     dt/tecnologia — nenhum dado pessoal).
  3. Envia ao stage STAGE do Snowflake via PUT/COPY (chave em env vars).

Variaveis de ambiente obrigatorias (nunca hardcoded):
  SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD,
  SNOWFLAKE_WAREHOUSE (default COMPUTE_WH),
  SNOWFLAKE_DATABASE (default PLATAFORMA_VIVA),
  SNOWFLAKE_SCHEMA   (default STAGE)

Uso:
  python3 carga_gold_snowflake.py            # carga real
  python3 carga_gold_snowflake.py --dry-run  # so exporta CSV local
"""
import argparse
import csv
import os
import sys
import tempfile
from pathlib import Path

TABELAS = {
    "stage_gold_operacao_diaria": ["dt", "projeto", "origem", "eventos"],
    "stage_gold_radar_demanda": [
        "dt", "tecnologia", "vagas", "vagas_com_tec", "pct_vagas", "pct_media_7d"
    ],
}

DUCKDB_DEFAULT = "/opt/plataforma-viva/transformacao/plataforma.duckdb"


def exp_var(nome, default=None, obrigatorio=False):
    v = os.environ.get(nome, default)
    if obrigatorio and not v:
        sys.exit(f"[ERRO] variavel {nome} nao definida (obrigatoria)")
    return v


def exportar_duckdb(duckdb_path, outdir):
    """Exporta as 2 tabelas gold do DuckDB para CSV (anonimizado)."""
    try:
        import duckdb
    except ImportError:
        sys.exit("[ERRO] duckdb nao instalado no venv. pip install duckdb")
    con = duckdb.connect(duckdb_path, read_only=True)
    gerados = []
    for tabela, cols in TABELAS.items():
        # a gold em duckdb pode estar em main ou no schema gold
        for schema in ("main", "gold", "GOLD"):
            try:
                con.execute(f"select count(*) from {schema}.{tabela}")
            except Exception:
                continue
            destino = Path(outdir) / f"{tabela}.csv"
            with open(destino, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(cols)
                rows = con.execute(
                    f"select {', '.join(cols)} from {schema}.{tabela}"
                ).fetchall()
                for r in rows:
                    w.writerow(r)
            gerados.append((tabela, str(destino), len(rows)))
            break
        else:
            print(f"[AVISO] tabela {tabela} nao encontrada no duckdb")
    con.close()
    return gerados


def carga_snowflake(gerados):
    """Envia CSV ao Snowflake via PUT+COPY; idempotente (TRUNCATE antes)."""
    try:
        import snowflake.connector
    except ImportError:
        sys.exit("[ERRO] snowflake-connector-python nao instalado")
    account = exp_var("SNOWFLAKE_ACCOUNT", obrigatorio=True)
    user = exp_var("SNOWFLAKE_USER", obrigatorio=True)
    pwd = exp_var("SNOWFLAKE_PASSWORD", obrigatorio=True)
    wh = exp_var("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH")
    db = exp_var("SNOWFLAKE_DATABASE", "PLATAFORMA_VIVA")
    sc = exp_var("SNOWFLAKE_SCHEMA", "STAGE")
    role = exp_var("SNOWFLAKE_ROLE", "ACCOUNTADMIN")

    conn = snowflake.connector.connect(
        account=account, user=user, password=pwd,
        warehouse=wh, database=db, schema=sc, role=role
    )
    cur = conn.cursor()
    cur.execute(f"CREATE SCHEMA IF NOT EXISTS {db}.{sc}")
    cur.execute(f"CREATE SCHEMA IF NOT EXISTS {db}.GOLD")
    for tabela, caminho, n in gerados:
        cols = TABELAS[tabela]
        coldef = ", ".join(
            f"{c} NUMBER" if c in ("eventos", "vagas", "vagas_com_tec")
            else (f"{c} FLOAT" if c.startswith("pct_") else f"{c} STRING")
            for c in cols
        )
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS {db}.{sc}.{tabela.upper()} ({coldef})"
        )
        cur.execute(f"TRUNCATE TABLE {db}.{sc}.{tabela.upper()}")
        cur.execute(
            f"PUT file://{caminho} @%{tabela.upper()} OVERWRITE=TRUE"
        )
        cur.execute(
            f"COPY INTO {db}.{sc}.{tabela.upper()} "
            f"FROM @%{tabela.upper()} FILE_FORMAT=(TYPE=CSV SKIP_HEADER=1)"
        )
        print(f"[OK] {tabela}: {n} linhas carregadas")
    cur.close()
    conn.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="so exporta CSV local, sem conectar no Snowflake")
    ap.add_argument("--duckdb", default=os.environ.get("DUCKDB_PATH", DUCKDB_DEFAULT))
    args = ap.parse_args()
    if not Path(args.duckdb).exists():
        sys.exit(f"[ERRO] duckdb nao encontrado em {args.duckdb}")
    outdir = tempfile.mkdtemp(prefix="pv_gold_")
    print(f"[INFO] exportando gold para {outdir}")
    gerados = exportar_duckdb(args.duckdb, outdir)
    for tabela, caminho, n in gerados:
        print(f"[INFO] {tabela}: {n} linhas -> {caminho}")
    if args.dry_run:
        print("[INFO] dry-run: nenhuma conexao com Snowflake")
        return
    carga_snowflake(gerados)


if __name__ == "__main__":
    main()
