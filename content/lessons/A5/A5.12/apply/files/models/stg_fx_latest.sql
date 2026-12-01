-- Staging: US dollars per unit of each currency on the latest date in fx_rates.
with latest as (
    select max(date) as date from {{ source('firm', 'fx_rates') }}
)
select currency, usd_per_unit
from {{ source('firm', 'fx_rates') }}
where date = (select date from latest)
