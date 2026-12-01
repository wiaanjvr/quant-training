-- Camille's month-end currency moves. Write your query below.
SELECT currency, date, usd_per_unit FROM fx_rates ORDER BY currency, date LIMIT 10;
