# Protocolo de Eventos — codall.eventos

Estende `contratos/codall_eventos.yml` do projeto Plataforma Viva (origem).

## Envelope (produção)
```json
{
  "event_id": "<projeto>-<sequencial>",
  "ts":       "2026-11-30T23:10:34",
  "dt":       "2026-11-30",
  "origem":   "governanca|tarefa|restart|inspecao|chat|pontes",
  "projeto":  "codall|euprofessor|wellgois|jogandologica|meuingles|outros",
  "categoria":"<string>",
  "qtd":      1
}
```

## Garantias desejadas
- **At-least-once** no Redpanda (padrão).
- **Idempotência no consumidor**: chave = `event_id`; reentrega deve ser descartada.
- **Sem PII**: proibido nome/email/telefone/IP/CPF. Apenas agregados.

## Tópico de teste
`codall.eventos.teste` — criado sob demanda pelo teste, retenção 1h.
Produção não é afetada; o consumidor de produção (`plataforma-viva-landing`)
não lê esse tópico.

## Chave de partição
`event_id` (garante mesma partição para o mesmo evento — habilita idempotência
no produtor com `enable.idempotence=true`).
