INSERT INTO fx_rates (date, currency, usd_per_unit)
SELECT date, currency, usd_per_unit FROM fx_vendor_file WHERE true
ON CONFLICT (date, currency) DO UPDATE SET usd_per_unit = excluded.usd_per_unit;

SELECT date, currency, usd_per_unit
FROM fx_rates
WHERE date >= '2026-10-30'
ORDER BY date, currency;
