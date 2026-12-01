-- The chart asks for one ticker and a range of dates: equality column first, range column second.
-- The primary key's index is (date, ticker), the wrong way round for this question.
CREATE INDEX idx_prices_ticker_date ON prices (ticker, date);

-- The statement asks for one account and a range of dates.
CREATE INDEX idx_transactions_account_date ON transactions (account_id, date);

-- The window is computed after WHERE, so the inner query reads KGN from the start of August: the first
-- September rows then average a full 20 closes. The outer query keeps September.
SELECT date, close, ma20
FROM (
    SELECT date, close,
           AVG(close) OVER (ORDER BY date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS ma20
    FROM prices
    WHERE ticker = 'KGN' AND date >= '2026-08-01' AND date < '2026-10-01'
)
WHERE date >= '2026-09-01'
ORDER BY date;
