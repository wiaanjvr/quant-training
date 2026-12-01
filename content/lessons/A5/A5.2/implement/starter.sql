-- The Okafor Family Trust (client C012): every position in US dollars at the rates of 30 October 2026.
-- `holdings` has the positions, `accounts` the owner and currency, `securities` the names and `fx_rates`
-- the rates. Replace this query.
SELECT h.account_id, h.ticker, h.market_value
FROM holdings AS h
WHERE h.account_id = 'ACC0053';
