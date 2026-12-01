-- Staging: one row per account.
select
    account_id,
    client_id,
    account_type,
    currency
from {{ source('firm', 'accounts') }}
