-- Naledi's volume check for HVU and KGN. Write your query below.
SELECT ticker, date, volume FROM prices WHERE ticker IN ('HVU', 'KGN') ORDER BY ticker, date;
