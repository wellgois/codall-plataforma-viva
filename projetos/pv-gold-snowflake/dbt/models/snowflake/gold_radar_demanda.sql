select
    cast(dt as date)                        as dt,
    tecnologia,
    cast(vagas as number(38,0))             as vagas,
    cast(vagas_com_tec as number(38,0))     as vagas_com_tec,
    cast(pct_vagas as float)                as pct_vagas,
    cast(pct_media_7d as float)             as pct_media_7d
from {{ source('pv_stage', 'stage_gold_radar_demanda') }}
where dt is not null
