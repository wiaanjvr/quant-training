-- The security master: the firm's own permanent number for each security, tickers kept as a history,
-- and prices keyed by the number rather than by a ticker that can change or be reused.

CREATE TABLE securities (
    security_id INTEGER PRIMARY KEY,            -- assigned once, never changed, never reused
    name        TEXT NOT NULL,
    sector      TEXT NOT NULL,
    currency    TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR'))
) STRICT;

CREATE TABLE tickers (
    security_id INTEGER NOT NULL REFERENCES securities (security_id),
    ticker      TEXT NOT NULL,
    valid_from  TEXT NOT NULL,                  -- first day under this ticker, inclusive
    valid_to    TEXT,                           -- the day after the last; NULL while still in use
    PRIMARY KEY (ticker, valid_from),           -- a ticker can return, but not twice on the same day
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) STRICT;

-- At most one ticker in use per security, and each ticker in use by at most one security.
CREATE UNIQUE INDEX one_current_ticker_per_security ON tickers (security_id) WHERE valid_to IS NULL;
CREATE UNIQUE INDEX one_security_per_current_ticker ON tickers (ticker) WHERE valid_to IS NULL;

CREATE TABLE prices (
    security_id INTEGER NOT NULL REFERENCES securities (security_id),
    date        TEXT NOT NULL,
    close       REAL NOT NULL CHECK (close > 0),
    PRIMARY KEY (security_id, date)
) STRICT;

INSERT INTO securities (name, sector, currency)
SELECT DISTINCT h.company, l.sector, l.currency
FROM vendor_ticker_history AS h
JOIN legacy_securities AS l ON l.name = h.company
ORDER BY h.company;

-- The vendor's last_day is inclusive; valid_to is the day after it, so that periods are half-open.
INSERT INTO tickers (security_id, ticker, valid_from, valid_to)
SELECT s.security_id, h.ticker, h.first_day, date(h.last_day, '+1 day')
FROM vendor_ticker_history AS h
JOIN securities AS s ON s.name = h.company;

-- Each close belongs to the security that held its ticker on its date. Joining on the ticker alone
-- would give every MRL close two owners. A close that is not a number above zero is left behind.
INSERT INTO prices (security_id, date, close)
SELECT t.security_id, p.date, p.close
FROM legacy_prices AS p
JOIN tickers AS t
  ON t.ticker = p.ticker
 AND t.valid_from <= p.date
 AND (t.valid_to IS NULL OR p.date < t.valid_to)
WHERE typeof(p.close) IN ('real', 'integer') AND p.close > 0;

-- Marlowe Instruments' whole history, with the ticker it traded under on each date.
SELECT p.date, t.ticker, p.close
FROM prices AS p
JOIN securities AS s ON s.security_id = p.security_id
JOIN tickers AS t
  ON t.security_id = p.security_id
 AND t.valid_from <= p.date
 AND (t.valid_to IS NULL OR p.date < t.valid_to)
WHERE s.name = 'Marlowe Instruments'
ORDER BY p.date;
