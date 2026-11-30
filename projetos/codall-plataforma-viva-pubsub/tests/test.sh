#!/usr/bin/env bash
# Publica 200 (com 20 duplicatas) em topico de teste e consome com grupo isolado.
set -euo pipefail
PASTA="$(cd "$(dirname "$0")/.." && pwd)"
CONT=plataforma-viva-stream-consumidor-1
docker cp "$PASTA/tests/produtor_teste.py" "$CONT":/tmp/produtor_teste.py
docker exec "$CONT" python /tmp/produtor_teste.py
docker exec "$CONT" python - <<'PY'
import json, time
from confluent_kafka import Consumer
from collections import Counter
c = Consumer({"bootstrap.servers": "redpanda:9092",
              "group.id": "grupo-teste-pubsub-" + str(int(time.time())),
              "auto.offset.reset": "earliest", "enable.auto.commit": False})
c.subscribe(["codall.eventos.teste"])
vistos = Counter(); total = 0; deadline = time.time() + 15
while time.time() < deadline:
    m = c.poll(0.5)
    if m is None: continue
    if m.error(): continue
    try:
        e = json.loads(m.value())
        vistos[e["event_id"]] += 1; total += 1
    except Exception: pass
c.close()
unicos = len(vistos); dup = sum(1 for v in vistos.values() if v > 1)
pii = sum(1 for k in vistos if any(x in k for x in ["@", " ", ","]))
print(f"total={total} unicos={unicos} dups={dup} pii_suspeita={pii}")
assert total >= 200, "consumiu menos que o publicado"
assert unicos == 180, f"esperado 180 unicos, obteve {unicos}"
assert pii == 0, "chaves parecem conter PII"
print("PASS: idempotencia e sem PII")
PY
