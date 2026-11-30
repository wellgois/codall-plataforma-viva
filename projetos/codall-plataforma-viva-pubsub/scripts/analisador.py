"""Analisador de saude pub/sub - roda dentro do container stream-consumidor.

Consome N eventos de codall.eventos com grupo isolado, calcula:
 - contagem por dia / projeto / origem / categoria
 - duplicatas (mesmo event_id em >=2 registros)
 - atraso (ts do evento vs agora)
 - aderencia ao contrato (campos obrigatorios, tipos)
Imprime JSON no stdout. Isolado de producao (grupo proprio).
"""
import json, sys, time, datetime as dt
from collections import Counter, defaultdict
from confluent_kafka import Consumer

BROKER = "redpanda:9092"
TOPICO = "codall.eventos"

def main(n):
    c = Consumer({
        "bootstrap.servers": BROKER,
        "group.id": "grupo-codall-plataforma-viva-pubsub-analise",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    c.subscribe([TOPICO])
    vistos = defaultdict(int)
    por_dia, por_projeto, por_origem, por_cat = Counter(), Counter(), Counter(), Counter()
    invalidos = []
    atraso_amostra = []
    inicio = time.time()
    lidos = 0
    deadline = inicio + 20
    while lidos < n and time.time() < deadline:
        m = c.poll(0.5)
        if m is None:
            continue
        if m.error():
            continue
        try:
            e = json.loads(m.value())
        except Exception:
            invalidos.append({"motivo": "json"})
            continue
        falt = [k for k in ("event_id","ts","dt","origem","projeto","categoria","qtd") if k not in e]
        if falt:
            invalidos.append({"motivo": "campos", "faltando": falt})
            continue
        vistos[e["event_id"]] += 1
        por_dia[e["dt"]] += int(e["qtd"])
        por_projeto[e["projeto"]] += int(e["qtd"])
        por_origem[e["origem"]] += int(e["qtd"])
        por_cat[e["categoria"]] += int(e["qtd"])
        try:
            ts = dt.datetime.fromisoformat(e["ts"])
            atraso_amostra.append((dt.datetime.utcnow() - ts).total_seconds())
        except Exception:
            pass
        lidos += 1
    c.close()
    dup = [{"event_id": k, "repeticoes": v} for k, v in vistos.items() if v > 1]
    atraso_amostra.sort()
    def pct(p):
        if not atraso_amostra:
            return None
        i = int(len(atraso_amostra) * p) - 1
        return round(atraso_amostra[max(i, 0)], 1)
    out = {
        "gerado_em": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "topico": TOPICO,
        "lidos": lidos,
        "unicos": len(vistos),
        "duplicatas": len(dup),
        "duplicatas_amostra": dup[:10],
        "invalidos": len(invalidos),
        "invalidos_amostra": invalidos[:10],
        "por_dia": dict(por_dia),
        "por_projeto": dict(por_projeto),
        "por_origem": dict(por_origem),
        "por_categoria": dict(sorted(por_cat.items(), key=lambda x: -x[1])),
        "atraso_p50_s": pct(0.5),
        "atraso_p95_s": pct(0.95),
        "duracao_s": round(time.time() - inicio, 2),
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    main(n)
