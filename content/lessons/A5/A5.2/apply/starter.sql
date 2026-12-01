-- Valuation report: the Nkosi Family Trust (client C023), priced from the vendor's listing feed at the
-- close of 30 October 2026. Market values are in each account's currency.
SELECT a.account_id,
       h.ticker,
       l.exchange,
       l.currency,
       h.quantity,
       p.close,
       h.quantity * p.close AS market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN listings AS l ON l.ticker = h.ticker
JOIN listing_prices AS p ON p.listing_id = l.listing_id AND p.date = '2026-10-30'
WHERE a.client_id = 'C023'
ORDER BY a.account_id, h.ticker;
