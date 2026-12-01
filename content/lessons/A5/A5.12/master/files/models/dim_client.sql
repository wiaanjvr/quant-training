{{ config(materialized='table') }}
-- Dimension: one row per client.
select client_id, client_name, segment, base_currency, adviser
from {{ ref('stg_clients') }}
