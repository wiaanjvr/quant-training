{{ config(materialized='table') }}
-- Dimension: one row per security.
select ticker, security_name, sector, currency
from {{ ref('stg_securities') }}
