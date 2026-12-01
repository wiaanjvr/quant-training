-- Dev's copy of the vendor's October feed for two shares, as it was delivered.
CREATE TABLE vendor_feed (
    date   TEXT NOT NULL,
    ticker TEXT NOT NULL,
    close  REAL NOT NULL,
    PRIMARY KEY (date, ticker)
);
INSERT INTO vendor_feed
SELECT date, ticker, close FROM prices
WHERE ticker IN ('HVU', 'AMM') AND date BETWEEN '2026-10-01' AND '2026-10-30';
DELETE FROM vendor_feed WHERE ticker = 'HVU' AND date IN ('2026-10-07', '2026-10-19', '2026-10-20');
DELETE FROM vendor_feed WHERE ticker = 'AMM' AND date IN ('2026-10-20', '2026-10-23');
