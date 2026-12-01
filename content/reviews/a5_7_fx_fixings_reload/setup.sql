-- The vendor's file of fixings, staged exactly as it arrived this morning. It repeats Friday's three
-- fixings, with the rand corrected, and adds Monday's.
CREATE TABLE fx_vendor_file (
    date         TEXT NOT NULL,
    currency     TEXT NOT NULL,
    usd_per_unit REAL NOT NULL
);

INSERT INTO fx_vendor_file (date, currency, usd_per_unit) VALUES
    ('2026-10-30', 'EUR', 1.067683),
    ('2026-10-30', 'GBP', 1.230671),
    ('2026-10-30', 'ZAR', 0.057147),
    ('2026-11-02', 'EUR', 1.069214),
    ('2026-11-02', 'GBP', 1.232905),
    ('2026-11-02', 'ZAR', 0.057382);
