-- Naledi's private-markets funds: each administrator values its fund at a quarter end and sends the statement
-- weeks later; a statement can be revised by a later one for the same quarter end. Fund names are fictional.
CREATE TABLE fund_navs (
    fund           TEXT NOT NULL,
    valuation_date TEXT NOT NULL,   -- the quarter end the NAV describes
    received_on    TEXT NOT NULL,   -- the day the statement arrived
    nav_per_unit   REAL NOT NULL,   -- in the fund's currency
    PRIMARY KEY (fund, valuation_date, received_on)
) STRICT;
INSERT INTO fund_navs (fund, valuation_date, received_on, nav_per_unit) VALUES
    ('Harrowgate Infrastructure II', '2025-09-30', '2025-11-14', 1.1824),
    ('Harrowgate Infrastructure II', '2025-12-31', '2026-02-20', 1.2011),
    ('Harrowgate Infrastructure II', '2026-03-31', '2026-05-15', 1.2153),
    ('Harrowgate Infrastructure II', '2026-06-30', '2026-08-14', 1.2290),
    ('Kestrel Ventures III', '2025-09-30', '2025-12-05', 2.0410),
    ('Kestrel Ventures III', '2025-12-31', '2026-03-13', 2.1185),
    ('Kestrel Ventures III', '2025-12-31', '2026-06-02', 1.9870),
    ('Kestrel Ventures III', '2026-03-31', '2026-06-05', 1.9512),
    ('Northmoor Property Debt', '2025-09-30', '2025-10-24', 0.9978),
    ('Northmoor Property Debt', '2025-12-31', '2026-01-23', 1.0042),
    ('Northmoor Property Debt', '2026-03-31', '2026-05-05', 1.0105),
    ('Northmoor Property Debt', '2025-12-31', '2026-05-11', 1.0016),
    ('Northmoor Property Debt', '2026-06-30', '2026-07-24', 1.0131),
    ('Saltmarsh Growth Equity', '2025-12-31', '2026-02-27', 1.4502),
    ('Saltmarsh Growth Equity', '2025-12-31', '2026-04-17', 1.4388),
    ('Saltmarsh Growth Equity', '2026-03-31', '2026-05-29', 1.4720);
