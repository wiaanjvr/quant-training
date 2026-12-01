-- Each position needs its security's last close on or before the month end. An index sorted by ticker,
-- then date, finds it in one step from the end of that ticker's prices: (ticker=? AND date<?). Including
-- close makes it covering, so the table itself is never read for the lookup.
CREATE INDEX idx_prices_ticker_date_close ON prices (ticker, date, close);

-- The same query, with every indexed column compared as it is stored:
--   * date(p.date) <= ... and ORDER BY date(p.date): plain p.date, so the index can search and the rows
--     arrive in date order without a sort;
--   * strftime(...) = ... in the join to fx_rates: plain fx.date, so the primary key (date, currency) can
--     search. It stays in the LEFT JOIN's ON: in WHERE it would discard the dollar positions, which have
--     no fixing, and turn the outer join into an inner one;
--   * substr(date, 1, 10) on transactions: plain date. That part still scans, and should: it needs nearly
--     every trade before the month end.
-- Suspended securities still get their last close, and USD positions still convert at 1.0.
SELECT c.client_id, s.currency,
       ROUND(SUM(pos.quantity
                 * (SELECT p.close FROM prices AS p
                    WHERE p.ticker = pos.ticker AND p.date <= '2026-09-30'
                    ORDER BY p.date DESC LIMIT 1)
                 * COALESCE(fx.usd_per_unit, 1.0)), 2)
           AS exposure_usd
FROM (SELECT account_id, ticker,
             SUM(CASE WHEN type = 'BUY' THEN quantity ELSE -quantity END) AS quantity
      FROM transactions
      WHERE type IN ('BUY', 'SELL') AND date <= '2026-09-30'
      GROUP BY account_id, ticker) AS pos
JOIN accounts AS a ON a.account_id = pos.account_id
JOIN clients AS c ON c.client_id = a.client_id
JOIN securities AS s ON s.ticker = pos.ticker
LEFT JOIN fx_rates AS fx ON fx.currency = s.currency AND fx.date = '2026-09-30'
WHERE pos.quantity > 0
GROUP BY c.client_id, s.currency
ORDER BY c.client_id, s.currency;
