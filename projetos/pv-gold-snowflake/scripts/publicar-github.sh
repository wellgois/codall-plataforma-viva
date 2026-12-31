#!/usr/bin/env bash
# Publica projetos/pv-gold-snowflake no repo codall-plataforma-viva (branch main).
# Commita SOMENTE este subpath. Nao mexe em outros projetos do repo.
set -euo pipefail
GITROOT="/opt/plataforma-viva"
SUBPASTA="projetos/pv-gold-snowflake"
cd "$GITROOT"

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "ERRO: nao e repo git"; exit 1; }

echo "-- untracked/modificados em $SUBPASTA --"
git status --porcelain -- "$SUBPASTA" | head -60

if [ -z "$(git status --porcelain -- "$SUBPASTA")" ]; then
  echo "INFO: nada para commitar em $SUBPASTA"
else
  git add -A -- "$SUBPASTA"
  git -c user.name="Codall" -c user.email="codall@localhost" \
      commit -m "feat(pv-gold-snowflake): camada gold Plataforma Viva no Snowflake (free tier) - dbt, airflow, scripts, aceite"
fi

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
git push -u origin "$BRANCH"
echo "OK: push de $SUBPASTA em origin/$BRANCH"
