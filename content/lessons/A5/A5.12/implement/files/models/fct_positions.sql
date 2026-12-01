{{ config(materialized='table') }}
-- Fact: one row per account and security, with the value converted to US dollars.
with holdings as (
    select * from {{ ref('stg_holdings') }}
),
accounts as (
    select * from {{ ref('stg_accounts') }}
),
fx as (
    select * from {{ ref('stg_fx_latest') }}
)
select
    h.account_id,
    a.client_id,
    h.ticker,
    h.quantity,
    a.currency,
    h.market_value,
    h.market_value * fx.usd_per_unit as market_value_usd
from holdings as h
join accounts as a on a.account_id = h.account_id
left join fx on fx.currency = a.currency
