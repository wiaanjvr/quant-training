-- Staging: one row per security.
select
    ticker,
    name as security_name,
    sector,
    currency
from {{ source('firm', 'securities') }}
