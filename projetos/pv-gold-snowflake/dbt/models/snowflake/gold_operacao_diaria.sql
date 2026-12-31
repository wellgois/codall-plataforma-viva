select
    cast(dt as date)               as dt,
    projeto,
    origem,
    cast(eventos as number(38,0))  as eventos
from {{ source('pv_stage', 'stage_gold_operacao_diaria') }}
where dt is not null
