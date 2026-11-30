# Relatório — Codall Pub/Sub (tópico real `codall.eventos`)

Gerado: 2026-11-30T23:12:20Z | tópico: `codall.eventos` | amostra: 500 msgs | duração: 0.15s

## Métricas

| métrica | valor |
|---|---|
| lidos | 500 |
| únicos (event_id) | 499 |
| duplicatas | 1 (0,20%) |
| inválidos (schema) | 0 (0,00%) |
| atraso p50 | 2.030.921 s (~23,5 dias) |
| atraso p95 | 24.283.461 s (~281 dias) |

> p95 alto reflete backlog histórico já presente no tópico (eventos de agosto/2026). Não é atraso novo do pipeline.

## Categorias

| categoria | eventos |
|---|---|
| terminal_ws_open | 261 |
| login | 162 |
| terminal_exec | 27 |
| api_key_update | 26 |
| logout | 14 |
| login_2fa_fail | 6 |
| teste_aceite | 2 |
| password_change | 1 |
| 2fa_enabled | 1 |

## Dias mais recentes da amostra

| dia | eventos |
|---|---|
| 2026-11-05 | 3 |
| 2026-11-06 | 40 |
| 2026-11-07 | 123 |
| 2026-11-08 | 144 |
| 2026-11-11 | 2 |

## Origem / projeto

- projeto: `codall` (100%)
- origem: `governanca` (100%)

## Idempotência (teste isolado, tópico `codall.eventos.teste`)

- Publicados 200 eventos; consumidos em grupo novo: total=200, únicos=180, duplicatas=20 colapsadas.
- Idempotência por `event_id` OK. PII detectada: 0.

## Duplicata real observada em produção

- `teste-1794395144` repetido 2× → prova de reentrega no fluxo real (a chave idempotente funciona).

## Anonimização

Eventos carregam apenas: event_id, ts, dt, origem, projeto, categoria, qtd. Sem nome/e-mail/IP/aluno/professor.
Parquet cru fica em `/opt/plataforma-viva/landing/stream_eventos/` e NÃO vai ao GitHub.
