-- Staging: the firm's clients, one row per client, renamed and tidied for the report.
select
    client_id,
    name as client_name,
    lower(segment) as segment,
    base_currency,
    adviser
from {{ source('firm', 'clients') }}
where onboarded <= '2025-12-31'
