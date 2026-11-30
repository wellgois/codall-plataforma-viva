#!/usr/bin/env bash
# Orquestra o analisador dentro do container ja existente (sem alterar servicos).
set -euo pipefail
PASTA="$(cd "$(dirname "$0")/.." && pwd)"
N="${1:-500}"
CONT=plataforma-viva-stream-consumidor-1
TMP=/tmp/analisador_pubsub.py
cp "$PASTA/scripts/analisador.py" "$TMP"
docker cp "$TMP" "$CONT":/tmp/analisador_pubsub.py
docker exec "$CONT" python /tmp/analisador_pubsub.py "$N" > "$PASTA/resultado/resumo.json"
rm -f "$TMP"
python3 -c "import json; d=json.load(open('$PASTA/resultado/resumo.json')); print('lidos=',d['lidos'],'unicos=',d['unicos'],'dups=',d['duplicatas'],'invalidos=',d['invalidos'])"
