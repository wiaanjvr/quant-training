-- Tobias's research sheet, imported as it was kept: one row per company per fiscal year, with the
-- company's details, and its analyst's, repeated on every row.
CREATE TABLE research_sheet (
    ticker        TEXT,
    company       TEXT,
    sector        TEXT,
    currency      TEXT,
    analyst       TEXT,
    analyst_email TEXT,
    fiscal_year   INTEGER,
    revenue_m     REAL,
    net_income_m  REAL
);

INSERT INTO research_sheet VALUES
    (' kmp', 'Kimber Paper', 'Basic Materials', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2023, 2467.13, 328.34),
    ('KMP ', 'Kimber Paper', 'Basic Materials', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2024, 2472.85, 303.31),
    ('KMP', 'Kimber Paper', 'Materials', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2025, 2495.71, 276.6),
    ('GRB', 'Garrowby Bank', 'Financials', 'GBP', 'Kwame Asante', 'k.asante@valeharrow.example', 2023, 26730.6, 4776.6),
    ('GRB', 'Garrowby Bank', 'Financials', 'GBP', 'Kwame Asante', 'k.asante@valeharrow.example', 2024, 27872.43, 5041.6),
    ('GRB', 'Garrowby Bank', 'Financials', 'GBP', 'Kwame Asante', 'kwame.asante@valeharrow.example', 2025, 29004.78, 5379.13),
    ('SLH', 'Silverton Household Products', 'Consumer Staples', 'EUR', 'Kwame Asante', 'k.asante@valeharrow.example', 2023, 8796.54, 532.27),
    ('SLH', 'Silverton Household Products', 'Consumer Staples', 'EUR', 'Kwame Asante', 'k.asante@valeharrow.example', 2023, 8796.54, 532.27),
    ('SLH', 'Silverton Household Products', 'Consumer Staples', 'EUR', 'Kwame Asante', 'kwame.asante@valeharrow.example', 2024, 8957.69, 522.98),
    ('SLH', 'Silverton Household', 'Consumer Staples', 'EUR', 'Kwame Asante', 'kwame.asante@valeharrow.example', 2025, 9302.26, 588.6),
    ('cdg', 'Cinder Gas', 'Energy', 'ZAR', 'Kwame Asante', 'k.asante@valeharrow.example', 2023, 2468.61, 149.04),
    ('CDG', 'Cinder Gas', 'Energy', 'ZAR', 'Kwame Asante', 'kwame.asante@valeharrow.example', 2024, 2325.23, 129.82),
    ('CDG', 'Cinder Gas', 'Energy', 'ZAR', 'Kwame Asante', 'kwame.asante@valeharrow.example', 2025, 2321.48, 113.21),
    ('ELB', 'Elmstead Biosciences', 'Healthcare', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2023, 828.91, -422.63),
    ('ELB', 'Elmstead Biosciences', 'Healthcare', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2024, 995.53, -387.28),
    ('ELB', 'Elmstead Biosciences', 'Healthcare', 'USD', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', 2025, 1172.23, -421.45),
    ('WRW', 'Windrush Water', 'Utilities', 'ZAR', 'Freya Halvorsen', 'freya.halvorsen@valeharrow.example', NULL, NULL, NULL);
