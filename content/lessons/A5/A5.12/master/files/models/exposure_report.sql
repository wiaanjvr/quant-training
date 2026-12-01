{{ config(materialized='table') }}
-- The exposure report: each client's holdings by sector, in US dollars, with the sector's weight.
with positions as (
    select * from {{ ref('fct_positions') }}
),
securities as (
    select * from {{ ref('dim_security') }}
),
clients as (
    select * from {{ ref('dim_client') }}
),
by_sector as (
    select p.client_id, s.sector, sum(p.market_value_usd) as value_usd
    from positions as p
    join securities as s on s.ticker = p.ticker
    group by p.client_id, s.sector
)
select
    c.client_id,
    c.client_name,
    b.sector,
    b.value_usd,
    b.value_usd / sum(b.value_usd) over (partition by c.client_id) as weight
from by_sector as b
join clients as c on c.client_id = b.client_id
