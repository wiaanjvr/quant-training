-- Weekdays in October 2026 with no HVU close in vendor_feed.
SELECT date, ticker, close FROM vendor_feed WHERE ticker = 'HVU' ORDER BY date;
