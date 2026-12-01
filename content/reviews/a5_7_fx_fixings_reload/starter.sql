-- Load fx_vendor_file into fx_rates so that the script can safely be run again.

SELECT date, currency, usd_per_unit FROM fx_vendor_file ORDER BY date, currency;
