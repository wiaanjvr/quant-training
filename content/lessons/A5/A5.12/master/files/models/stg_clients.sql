-- Staging: the firm's clients, one row per client, renamed and trimmed to what the report uses.
select
    client_id,
    name as client_name,
    segment,
    base_currency,
    adviser
from {{ source('firm', 'clients') }}
