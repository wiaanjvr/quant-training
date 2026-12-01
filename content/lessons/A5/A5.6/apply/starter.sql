-- Tobias's security master. Create securities, tickers and prices, load them from the legacy tables,
-- and finish with Marlowe Instruments' history. Write your SQL below.
SELECT ticker, date, close FROM legacy_prices WHERE ticker = 'MWI' ORDER BY date;
