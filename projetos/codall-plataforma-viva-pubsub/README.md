# codall-plataforma-viva-pubsub

Projeto da semana (Codall - Plataforma Viva): pipeline **Pub/Sub observável** sobre o
Redpanda já existente neste VPS, consumindo o tópico real `codall.eventos`.

## Objetivo
Medir a saúde do fluxo pub/sub do Plataforma Viva:
- **throughput** (eventos/dia e por categoria),
- **idempotência** (reentrega / event_id repetido),
- **atraso** (delta entre `ts` do evento e timestamp de ingestão),
- **aderência ao contrato** `contratos/codall_eventos.yml`.

Todos os dados são **agregados**: o contrato garante zero PII (origem, projeto,
categoria e qtd). Nenhum dado pessoal é lido, gravado ou publicado.

## Decisões
1. **Não alterar o app de origem.** Os scripts rodam via `docker exec` no container
   `plataforma-viva-stream-consumidor-1` (que já possui `confluent_kafka` e `pyarrow`).
   Nenhum Dockerfile, compose ou serviço do projeto original é modificado.
2. **Somente leitura.** Consumimos com `auto.offset.reset=earliest` e grupo isolado
   (`grupo-codall-plataforma-viva-pubsub-analise`) para não afetar o grupo real
   `plataforma-viva-landing`.
3. **Sem arquivos de dados na pasta publicada.** O resultado entregue é `resumo.json`
   (agregados) e `relatorio.md` derivado dele. Nada de CSV/Parquet/xlsx na pasta.
4. **Sem dataset público.** Usamos os dados reais do tópico `codall.eventos`.

## Limites
- Não substitui o consumidor de produção; é um observador paralelo.
- Não publica no tópico real (`codall.eventos`). O teste de idempotência usa o
  tópico isolado `codall.eventos.teste` (retenção 1h), documentado em `docs/protocolo.md`.
- Não entrega dashboard Power BI / .pbix — o equivalente é o `resultado/relatorio.md`
  gerado a partir do `resumo.json`.
- LIMITE: não há modelo Power BI, .pbix, tabela dinâmica nem dashboard gráfico
  publicado; a entrega analítica é markdown + JSON agregado.

## Como rodar
```bash
bash scripts/analisar.sh            # consome o tópico real, gera resultado/resumo.json
bash tests/test.sh                  # publica 200 (20 duplicatas) em tópico isolado e prova idempotência
```

## Estrutura
- `scripts/analisar.sh` — orquestra o `docker exec` do analisador.
- `scripts/analisador.py` — consumidor de análise (roda dentro do container).
- `tests/produtor_teste.py` — publica eventos sintéticos sem PII no tópico de teste.
- `tests/test.sh` — publica N eventos (com duplicatas controladas) e prova idempotência.
- `resultado/resumo.json` — agregados reais.
- `resultado/relatorio.md` — narrativa gerada a partir do resumo.
- `docs/protocolo.md` — contrato de evento e regra de idempotência.
