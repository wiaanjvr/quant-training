-- Staging: US dollars per unit of each currency on the latest date in fx_rates, and 1.0 for USD.
with latest as (
    select max(date) as date from {{ source('firm', 'fx_rates') }}
)
select currency, usd_per_unit
from {{ source('firm', 'fx_rates') }}
where date = (select date from latest)
union all
select 'USD', 1.0
