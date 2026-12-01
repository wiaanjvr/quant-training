-- How many listings does each of the family's securities have? BKL has two (JSE and A2X).
SELECT l.ticker, l.listing_id, l.is_primary
FROM listings AS l
WHERE l.ticker IN (SELECT h.ticker FROM holdings AS h JOIN accounts AS a ON a.account_id = h.account_id
                   WHERE a.client_id = 'C023')
ORDER BY l.ticker, l.listing_id;

-- The defect: `listings` has one row per listing, so joining it on ticker alone gave the dual-listed
-- share two rows, each priced on a different exchange. One price per security means the primary listing.
SELECT a.account_id,
       h.ticker,
       l.exchange,
       l.currency,
       h.quantity,
       p.close,
       h.quantity * p.close AS market_value
FROM holdings AS h
JOIN accounts AS a ON a.account_id = h.account_id
JOIN listings AS l ON l.ticker = h.ticker AND l.is_primary = 1
JOIN listing_prices AS p ON p.listing_id = l.listing_id AND p.date = '2026-10-30'
WHERE a.client_id = 'C023'
ORDER BY a.account_id, h.ticker;
