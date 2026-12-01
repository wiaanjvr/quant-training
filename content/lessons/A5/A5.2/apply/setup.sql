-- The price vendor's new feed, delivered per exchange listing rather than per company. Each security has
-- one primary listing; Blackwater Logistics also trades on a second South African exchange.
CREATE TABLE listings (
    listing_id TEXT PRIMARY KEY,
    ticker     TEXT NOT NULL REFERENCES securities (ticker),
    exchange   TEXT NOT NULL,
    currency   TEXT NOT NULL,
    is_primary INTEGER NOT NULL CHECK (is_primary IN (0, 1))
);

CREATE TABLE listing_prices (
    date       TEXT NOT NULL,
    listing_id TEXT NOT NULL REFERENCES listings (listing_id),
    close      REAL NOT NULL,
    PRIMARY KEY (date, listing_id)
);

INSERT INTO listings (listing_id, ticker, exchange, currency, is_primary)
SELECT ticker || '.' || exchange, ticker, exchange, currency, 1
FROM (
    SELECT ticker, currency,
           CASE currency WHEN 'USD' THEN 'NYSE' WHEN 'GBP' THEN 'LSE' WHEN 'EUR' THEN 'Euronext' ELSE 'JSE' END AS exchange
    FROM securities
);

INSERT INTO listings (listing_id, ticker, exchange, currency, is_primary)
VALUES ('BKL.A2X', 'BKL', 'A2X', 'ZAR', 0);

-- October 2026 closes. A primary listing's close is the close in `prices`; the secondary line trades a few
-- cents away from it.
INSERT INTO listing_prices (date, listing_id, close)
SELECT p.date, l.listing_id, p.close
FROM prices AS p
JOIN listings AS l ON l.ticker = p.ticker AND l.is_primary = 1
WHERE p.date >= '2026-10-01';

INSERT INTO listing_prices (date, listing_id, close)
SELECT date, 'BKL.A2X', ROUND(close + CASE WHEN CAST(substr(date, 9, 2) AS INTEGER) % 2 = 0 THEN 0.03 ELSE -0.02 END, 2)
FROM prices
WHERE ticker = 'BKL' AND date >= '2026-10-01';
