with problemas as (
    select 'gold_operacao_diaria' as modelo, count(*) as linhas
    from {{ ref('gold_operacao_diaria') }}
    where eventos < 0 or dt > current_date()
    union all
    select 'gold_radar_demanda' as modelo, count(*) as linhas
    from {{ ref('gold_radar_demanda') }}
    where vagas < 0 or vagas_com_tec < 0 or dt > current_date()
)
select * from problemas where linhas > 0
