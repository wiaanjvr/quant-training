-- Staging: positions at the close of 2026-10-30, one row per account and security.
select
    account_id,
    ticker,
    quantity,
    market_value
from {{ source('firm', 'holdings') }}
