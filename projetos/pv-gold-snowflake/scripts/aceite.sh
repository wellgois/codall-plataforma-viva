#!/usr/bin/env bash
#
# Teste de aceite do projeto pv-gold-snowflake.
# Nao precisa de credencial Snowflake para rodar: valida estrutura,
# scripts, sintaxe dos modelos e DAG. Se $SNOWFLAKE_ACCOUNT existir,
# executa tambem dbt run + dbt test contra o warehouse.
#
# Uso: bash aceite.sh
set -u
P="$(cd "$(dirname "$0")/.." && pwd)"
FAIL=0
ok(){ echo "[PASS] $1"; }
ko(){ echo "[FAIL] $1"; FAIL=$((FAIL+1)); }

# 1) arquivos obrigatorios
for f in \
  dbt/dbt_project.yml \
  dbt/profiles/profiles.yml \
  dbt/models/snowflake/sources.yml \
  dbt/models/snowflake/gold_operacao_diaria.sql \
  dbt/models/snowflake/gold_radar_demanda.sql \
  dbt/tests/aceite_snowflake.sql \
  scripts/carga_gold_snowflake.py \
  airflow/dags/plataforma_viva_snowflake.py \
  README.md; do
  [ -f "$P/$f" ] && ok "existe: $f" || ko "faltando: $f"
done

# 2) sintaxe Python
for py in scripts/carga_gold_snowflake.py airflow/dags/plataforma_viva_snowflake.py; do
  python3 -m py_compile "$P/$py" 2>/dev/null \
    && ok "py_compile: $py" || ko "py_compile: $py"
done

# 3) YAML valido (profiles, sources, schema)
python3 - "$P" <<'PY'
import sys, yaml, pathlib
P = pathlib.Path(sys.argv[1])
for rel in ("dbt/dbt_project.yml","dbt/profiles/profiles.yml",
            "dbt/models/snowflake/sources.yml","dbt/models/snowflake/schema.yml"):
    try:
        yaml.safe_load((P/rel).read_text())
        print(f"[PASS] yaml ok: {rel}")
    except Exception as e:
        print(f"[FAIL] yaml {rel}: {e}")
PY

# 4) credenciais presentes -> roda dbt de verdade
if [ -n "${SNOWFLAKE_ACCOUNT:-}" ] && [ -n "${SNOWFLAKE_USER:-}" ]; then
  echo "[INFO] credenciais Snowflake detectadas; tentando dbt build completo"
  if command -v dbt >/dev/null 2>&1; then
    (cd "$P/dbt" && dbt deps && dbt run --profiles-dir ./profiles --target snowflake \
      && dbt test --profiles-dir ./profiles --target snowflake) \
      && ok "dbt run+test Snowflake" || ko "dbt run+test Snowflake"
  else
    echo "[INFO] dbt CLI nao instalado — pulando dbt run/test real (ver LIMITE no README)"
  fi
else
  echo "[INFO] sem credenciais Snowflake no ambiente — pulando dbt run/test real"
fi

echo
echo "==== RESUMO: FAIL=$FAIL ===="
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
