"""Publica eventos sinteticos (SEM PII) em codall.eventos.teste para provar idempotencia."""
import json, datetime as dt
from confluent_kafka import Producer, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic

BROKER = "redpanda:9092"
TOP = "codall.eventos.teste"

def garantir_topico():
    a = AdminClient({"bootstrap.servers": BROKER})
    if TOP not in a.list_topics(timeout=5).topics:
        fs = a.create_topics([NewTopic(TOP, num_partitions=1, replication_factor=1,
                                       config={"retention.ms": "3600000"})])
        for f in fs.values():
            try:
                f.result()
            except KafkaException:
                pass

def main():
    garantir_topico()
    p = Producer({"bootstrap.servers": BROKER, "enable.idempotence": True,
                  "acks": "all", "client.id": "pubsub-teste"})
    agora = dt.datetime.utcnow().replace(microsecond=0)
    base = agora.isoformat()
    dia = agora.date().isoformat()
    for i in range(200):
        eid = f"teste-{i if i < 180 else i - 180}"
        e = {"event_id": eid, "ts": base, "dt": dia, "origem": "inspecao",
             "projeto": "codall", "categoria": "teste_idempotencia", "qtd": 1}
        p.produce(TOP, key=eid, value=json.dumps(e))
        p.poll(0)
    p.flush(10)
    print("publicados 200 (180 unicos + 20 reentregas)")

if __name__ == "__main__":
    main()
