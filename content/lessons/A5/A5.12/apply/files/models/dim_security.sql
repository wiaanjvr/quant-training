{{ config(materialized='table') }}
-- Dimension: one row per security, with its latest close for the report's footnote.
select
    s.ticker,
    s.security_name,
    s.sector,
    s.currency,
    p.close as last_close
from {{ ref('stg_securities') }} as s
join {{ source('firm', 'prices') }} as p on p.ticker = s.ticker
where p.date >= '2026-10-29'
