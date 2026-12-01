-- The sources for the research database, as Tobias handed them over. firm.db holds the firm's operational
-- tables; this script adds what the research database needs and the legacy tables do not keep.

-- 1. Ticker changes, as the exchange announced them. Arden Motors has traded under three tickers.
CREATE TABLE ticker_changes (
    old_ticker TEXT NOT NULL,
    new_ticker TEXT NOT NULL,
    effective  TEXT NOT NULL,   -- the first day of trading under new_ticker
    notice     TEXT NOT NULL,
    PRIMARY KEY (old_ticker, effective)
);
INSERT INTO ticker_changes (old_ticker, new_ticker, effective, notice) VALUES
    ('AHL', 'ARD',  '2024-03-04', 'Arden Holdings renamed Arden Automotive after selling its finance arm'),
    ('ARD', 'ARDM', '2025-06-02', 'Arden Automotive renamed Arden Motors on moving its listing');

-- The legacy list of securities gained a row whenever the vendor sent a ticker it did not know, so Arden
-- appears three times in it.
INSERT INTO securities (ticker, name, sector, currency, listed, beta)
SELECT 'AHL', 'Arden Holdings', sector, currency, listed, beta FROM securities WHERE ticker = 'ARDM'
UNION ALL
SELECT 'ARD', 'Arden Automotive', sector, currency, listed, beta FROM securities WHERE ticker = 'ARDM';

-- The vendor's closes and the custodian's transactions carry the ticker in use on the day.
UPDATE prices
SET ticker = CASE WHEN date < '2024-03-04' THEN 'AHL' ELSE 'ARD' END
WHERE ticker = 'ARDM' AND date < '2025-06-02';
UPDATE transactions
SET ticker = CASE WHEN date < '2024-03-04' THEN 'AHL' ELSE 'ARD' END
WHERE ticker = 'ARDM' AND date < '2025-06-02';

-- 2. The filings archive: every annual report and restatement the firm received, with the day it arrived
-- and the ticker printed on it. Figures in millions of the company's currency; dividend per share in units.
-- `fundamentals` is the legacy table the old loader overwrote: it holds only the latest figures.
CREATE TABLE filings (
    filing_id          INTEGER PRIMARY KEY,
    ticker             TEXT NOT NULL,
    fiscal_year        INTEGER NOT NULL,
    received_on        TEXT NOT NULL,
    document           TEXT NOT NULL CHECK (document IN ('annual report', 'restatement')),
    revenue_m          REAL NOT NULL,
    ebitda_m           REAL NOT NULL,
    net_income_m       REAL NOT NULL,
    total_assets_m     REAL NOT NULL,
    total_equity_m     REAL NOT NULL,
    total_debt_m       REAL NOT NULL,
    free_cash_flow_m   REAL NOT NULL,
    shares_m           REAL NOT NULL,
    dividend_per_share REAL NOT NULL
);

WITH arrivals (ticker, fiscal_year, received_on) AS (VALUES
    ('ABE', 2021, '2022-04-11'), ('ABE', 2022, '2023-04-10'), ('ABE', 2023, '2024-04-09'), ('ABE', 2024, '2025-04-09'), ('ABE', 2025, '2026-04-09'),
    ('ALD', 2021, '2022-04-20'), ('ALD', 2022, '2023-04-20'), ('ALD', 2023, '2024-04-22'), ('ALD', 2024, '2025-04-21'), ('ALD', 2025, '2026-04-20'),
    ('AMM', 2021, '2022-04-06'), ('AMM', 2022, '2023-04-06'), ('AMM', 2023, '2024-04-08'), ('AMM', 2024, '2025-04-07'), ('AMM', 2025, '2026-04-06'),
    ('ARDM', 2021, '2022-04-11'), ('ARDM', 2022, '2023-04-10'), ('ARDM', 2023, '2024-04-09'), ('ARDM', 2024, '2025-04-09'), ('ARDM', 2025, '2026-04-09'),
    ('ASE', 2021, '2022-02-04'), ('ASE', 2022, '2023-02-06'), ('ASE', 2023, '2024-02-05'), ('ASE', 2024, '2025-02-04'), ('ASE', 2025, '2026-02-04'),
    ('AVP', 2021, '2022-01-24'), ('AVP', 2022, '2023-01-24'), ('AVP', 2023, '2024-01-24'), ('AVP', 2024, '2025-01-24'), ('AVP', 2025, '2026-01-26'),
    ('BKL', 2021, '2022-04-07'), ('BKL', 2022, '2023-04-07'), ('BKL', 2023, '2024-04-08'), ('BKL', 2024, '2025-04-07'), ('BKL', 2025, '2026-04-07'),
    ('BMH', 2021, '2022-03-07'), ('BMH', 2022, '2023-03-06'), ('BMH', 2023, '2024-03-06'), ('BMH', 2024, '2025-03-06'), ('BMH', 2025, '2026-03-06'),
    ('BRE', 2021, '2022-02-21'), ('BRE', 2022, '2023-02-21'), ('BRE', 2023, '2024-02-21'), ('BRE', 2024, '2025-02-21'), ('BRE', 2025, '2026-02-23'),
    ('BSA', 2021, '2022-02-07'), ('BSA', 2022, '2023-02-06'), ('BSA', 2023, '2024-02-05'), ('BSA', 2024, '2025-02-05'), ('BSA', 2025, '2026-02-05'),
    ('BWS', 2021, '2022-03-21'), ('BWS', 2022, '2023-03-20'), ('BWS', 2023, '2024-03-20'), ('BWS', 2024, '2025-03-20'), ('BWS', 2025, '2026-03-20'),
    ('CDG', 2021, '2022-05-18'), ('CDG', 2022, '2023-05-18'), ('CDG', 2023, '2024-05-20'), ('CDG', 2024, '2025-05-19'), ('CDG', 2025, '2026-05-18'),
    ('CFA', 2021, '2022-03-07'), ('CFA', 2022, '2023-03-07'), ('CFA', 2023, '2024-03-07'), ('CFA', 2024, '2025-03-07'), ('CFA', 2025, '2026-03-09'),
    ('CGP', 2021, '2022-01-14'), ('CGP', 2022, '2023-01-16'), ('CGP', 2023, '2024-01-15'), ('CGP', 2024, '2025-01-14'), ('CGP', 2025, '2026-01-14'),
    ('CPM', 2021, '2022-03-31'), ('CPM', 2022, '2023-03-31'), ('CPM', 2023, '2024-04-01'), ('CPM', 2024, '2025-03-31'), ('CPM', 2025, '2026-03-31'),
    ('CRA', 2021, '2022-02-09'), ('CRA', 2022, '2023-02-09'), ('CRA', 2023, '2024-02-09'), ('CRA', 2024, '2025-02-10'), ('CRA', 2025, '2026-02-09'),
    ('CSM', 2021, '2022-02-21'), ('CSM', 2022, '2023-02-20'), ('CSM', 2023, '2024-02-20'), ('CSM', 2024, '2025-02-20'), ('CSM', 2025, '2026-02-20'),
    ('DNP', 2021, '2022-02-18'), ('DNP', 2022, '2023-02-20'), ('DNP', 2023, '2024-02-19'), ('DNP', 2024, '2025-02-18'), ('DNP', 2025, '2026-02-18'),
    ('DVR', 2021, '2022-02-14'), ('DVR', 2022, '2023-02-13'), ('DVR', 2023, '2024-02-12'), ('DVR', 2024, '2025-02-12'), ('DVR', 2025, '2026-02-12'),
    ('ELB', 2021, '2022-01-17'), ('ELB', 2022, '2023-01-16'), ('ELB', 2023, '2024-01-16'), ('ELB', 2024, '2025-01-16'), ('ELB', 2025, '2026-01-16'),
    ('EMW', 2021, '2022-03-07'), ('EMW', 2022, '2023-03-06'), ('EMW', 2023, '2024-03-05'), ('EMW', 2024, '2025-03-05'), ('EMW', 2025, '2026-03-05'),
    ('FEL', 2021, '2022-02-28'), ('FEL', 2022, '2023-02-27'), ('FEL', 2023, '2024-02-26'), ('FEL', 2024, '2025-02-26'), ('FEL', 2025, '2026-02-26'),
    ('FLM', 2021, '2022-04-21'), ('FLM', 2022, '2023-04-21'), ('FLM', 2023, '2024-04-22'), ('FLM', 2024, '2025-04-21'), ('FLM', 2025, '2026-04-21'),
    ('FNM', 2021, '2022-02-22'), ('FNM', 2022, '2023-02-22'), ('FNM', 2023, '2024-02-22'), ('FNM', 2024, '2025-02-24'), ('FNM', 2025, '2026-02-23'),
    ('GRB', 2021, '2022-03-10'), ('GRB', 2022, '2023-03-09'), ('GRB', 2023, '2024-03-14'), ('GRB', 2024, '2025-03-13'), ('GRB', 2025, '2026-03-12'),
    ('GWC', 2021, '2022-01-31'), ('GWC', 2022, '2023-01-30'), ('GWC', 2023, '2024-01-29'), ('GWC', 2024, '2025-01-29'), ('GWC', 2025, '2026-01-29'),
    ('HBR', 2021, '2022-01-21'), ('HBR', 2022, '2023-01-23'), ('HBR', 2023, '2024-01-22'), ('HBR', 2024, '2025-01-21'), ('HBR', 2025, '2026-01-21'),
    ('HLD', 2021, '2022-01-31'), ('HLD', 2022, '2023-01-30'), ('HLD', 2023, '2024-01-29'), ('HLD', 2024, '2025-01-29'), ('HLD', 2025, '2026-01-29'),
    ('HRL', 2021, '2022-05-16'), ('HRL', 2022, '2023-05-15'), ('HRL', 2023, '2024-05-14'), ('HRL', 2024, '2025-05-14'), ('HRL', 2025, '2026-05-14'),
    ('HVU', 2021, '2022-04-20'), ('HVU', 2022, '2023-04-20'), ('HVU', 2023, '2024-04-22'), ('HVU', 2024, '2025-04-21'), ('HVU', 2025, '2026-04-20'),
    ('HXR', 2021, '2022-03-28'), ('HXR', 2022, '2023-03-28'), ('HXR', 2023, '2024-03-28'), ('HXR', 2024, '2025-03-28'), ('HXR', 2025, '2026-03-30'),
    ('IRA', 2021, '2022-04-12'), ('IRA', 2022, '2023-04-12'), ('IRA', 2023, '2024-04-12'), ('IRA', 2024, '2025-04-14'), ('IRA', 2025, '2026-04-13'),
    ('JNF', 2021, '2022-01-21'), ('JNF', 2022, '2023-01-23'), ('JNF', 2023, '2024-01-22'), ('JNF', 2024, '2025-01-21'), ('JNF', 2025, '2026-01-21'),
    ('KGN', 2021, '2022-03-22'), ('KGN', 2022, '2023-03-22'), ('KGN', 2023, '2024-03-22'), ('KGN', 2024, '2025-03-24'), ('KGN', 2025, '2026-03-23'),
    ('KMP', 2021, '2022-03-17'), ('KMP', 2022, '2023-03-16'), ('KMP', 2023, '2024-03-21'), ('KMP', 2024, '2025-03-20'), ('KMP', 2025, '2026-03-19'),
    ('KSC', 2021, '2022-02-14'), ('KSC', 2022, '2023-02-13'), ('KSC', 2023, '2024-02-13'), ('KSC', 2024, '2025-02-13'), ('KSC', 2025, '2026-02-13'),
    ('LDR', 2021, '2022-04-04'), ('LDR', 2022, '2023-04-03'), ('LDR', 2023, '2024-04-03'), ('LDR', 2024, '2025-04-03'), ('LDR', 2025, '2026-04-03'),
    ('LKD', 2021, '2022-03-21'), ('LKD', 2022, '2023-03-20'), ('LKD', 2023, '2024-03-19'), ('LKD', 2024, '2025-03-19'), ('LKD', 2025, '2026-03-19'),
    ('LWO', 2021, '2022-02-28'), ('LWO', 2022, '2023-02-27'), ('LWO', 2023, '2024-02-26'), ('LWO', 2024, '2025-02-26'), ('LWO', 2025, '2026-02-26'),
    ('MDO', 2021, '2022-03-18'), ('MDO', 2022, '2023-03-20'), ('MDO', 2023, '2024-03-18'), ('MDO', 2024, '2025-03-18'), ('MDO', 2025, '2026-03-18'),
    ('MMU', 2021, '2022-02-03'), ('MMU', 2022, '2023-02-03'), ('MMU', 2023, '2024-02-05'), ('MMU', 2024, '2025-02-03'), ('MMU', 2025, '2026-02-03'),
    ('MSG', 2021, '2022-04-11'), ('MSG', 2022, '2023-04-10'), ('MSG', 2023, '2024-04-10'), ('MSG', 2024, '2025-04-10'), ('MSG', 2025, '2026-04-10'),
    ('NGB', 2021, '2022-02-17'), ('NGB', 2022, '2023-02-17'), ('NGB', 2023, '2024-02-19'), ('NGB', 2024, '2025-02-17'), ('NGB', 2025, '2026-02-17'),
    ('OKG', 2021, '2022-03-11'), ('OKG', 2022, '2023-03-13'), ('OKG', 2023, '2024-03-11'), ('OKG', 2024, '2025-03-11'), ('OKG', 2025, '2026-03-11'),
    ('PNF', 2021, '2022-03-21'), ('PNF', 2022, '2023-03-20'), ('PNF', 2023, '2024-03-20'), ('PNF', 2024, '2025-03-20'), ('PNF', 2025, '2026-03-20'),
    ('QLN', 2021, '2022-02-28'), ('QLN', 2022, '2023-02-27'), ('QLN', 2023, '2024-02-26'), ('QLN', 2024, '2025-02-26'), ('QLN', 2025, '2026-02-26'),
    ('QWL', 2021, '2022-05-02'), ('QWL', 2022, '2023-05-01'), ('QWL', 2023, '2024-04-30'), ('QWL', 2024, '2025-04-30'), ('QWL', 2025, '2026-04-30'),
    ('RVD', 2021, '2022-04-18'), ('RVD', 2022, '2023-04-17'), ('RVD', 2023, '2024-04-16'), ('RVD', 2024, '2025-04-16'), ('RVD', 2025, '2026-04-16'),
    ('SBT', 2021, '2022-04-20'), ('SBT', 2022, '2023-04-20'), ('SBT', 2023, '2024-04-22'), ('SBT', 2024, '2025-04-21'), ('SBT', 2025, '2026-04-20'),
    ('SLH', 2021, '2022-03-28'), ('SLH', 2022, '2023-03-28'), ('SLH', 2023, '2024-03-28'), ('SLH', 2024, '2025-03-28'), ('SLH', 2025, '2026-03-30'),
    ('SLP', 2021, '2022-03-29'), ('SLP', 2022, '2023-03-29'), ('SLP', 2023, '2024-03-29'), ('SLP', 2024, '2025-03-31'), ('SLP', 2025, '2026-03-30'),
    ('SRR', 2021, '2022-03-23'), ('SRR', 2022, '2023-03-23'), ('SRR', 2023, '2024-03-25'), ('SRR', 2024, '2025-03-24'), ('SRR', 2025, '2026-03-23'),
    ('STC', 2021, '2022-03-10'), ('STC', 2022, '2023-03-10'), ('STC', 2023, '2024-03-11'), ('STC', 2024, '2025-03-10'), ('STC', 2025, '2026-03-10'),
    ('THB', 2021, '2022-02-21'), ('THB', 2022, '2023-02-20'), ('THB', 2023, '2024-02-20'), ('THB', 2024, '2025-02-20'), ('THB', 2025, '2026-02-20'),
    ('TMH', 2021, '2022-04-14'), ('TMH', 2022, '2023-04-14'), ('TMH', 2023, '2024-04-15'), ('TMH', 2024, '2025-04-14'), ('TMH', 2025, '2026-04-14'),
    ('TRS', 2021, '2022-03-22'), ('TRS', 2022, '2023-03-22'), ('TRS', 2023, '2024-03-22'), ('TRS', 2024, '2025-03-24'), ('TRS', 2025, '2026-03-23'),
    ('VRC', 2021, '2022-04-28'), ('VRC', 2022, '2023-04-28'), ('VRC', 2023, '2024-04-29'), ('VRC', 2024, '2025-04-28'), ('VRC', 2025, '2026-04-28'),
    ('WRH', 2021, '2022-01-26'), ('WRH', 2022, '2023-01-26'), ('WRH', 2023, '2024-01-26'), ('WRH', 2024, '2025-01-27'), ('WRH', 2025, '2026-01-26'),
    ('WRW', 2021, '2022-04-04'), ('WRW', 2022, '2023-04-04'), ('WRW', 2023, '2024-04-04'), ('WRW', 2024, '2025-04-04'), ('WRW', 2025, '2026-04-06'),
    ('YRP', 2021, '2022-02-28'), ('YRP', 2022, '2023-02-27'), ('YRP', 2023, '2024-02-26'), ('YRP', 2024, '2025-02-26'), ('YRP', 2025, '2026-02-26')
),
-- Three annual reports were later restated; these are the figures as first reported.
as_first_reported (ticker, fiscal_year, revenue_m, ebitda_m, net_income_m, total_assets_m, total_equity_m) AS (VALUES
    ('ARDM', 2024, 545.57, 92.17, 44.87, 647.52, 241.49),
    ('KMP', 2024, 2472.85, 656.75, 341.95, 2229.20, 1126.09),
    ('FNM', 2025, 3871.40, 1027.73, 588.62, 7283.62, 3725.41)
),
restatements (ticker, fiscal_year, received_on) AS (VALUES
    ('ARDM', 2024, '2025-09-15'),
    ('KMP', 2024, '2025-11-04'),
    ('FNM', 2025, '2026-08-17')
),
documents AS (
    SELECT a.ticker, a.fiscal_year, a.received_on, 'annual report' AS document,
           COALESCE(r.revenue_m, f.revenue_m) AS revenue_m, COALESCE(r.ebitda_m, f.ebitda_m) AS ebitda_m,
           COALESCE(r.net_income_m, f.net_income_m) AS net_income_m,
           COALESCE(r.total_assets_m, f.total_assets_m) AS total_assets_m,
           COALESCE(r.total_equity_m, f.total_equity_m) AS total_equity_m,
           f.total_debt_m, f.free_cash_flow_m, f.shares_m, f.dividend_per_share
    FROM arrivals AS a
    JOIN fundamentals AS f ON f.ticker = a.ticker AND f.fiscal_year = a.fiscal_year
    LEFT JOIN as_first_reported AS r ON r.ticker = a.ticker AND r.fiscal_year = a.fiscal_year
    UNION ALL
    SELECT s.ticker, s.fiscal_year, s.received_on, 'restatement',
           f.revenue_m, f.ebitda_m, f.net_income_m, f.total_assets_m, f.total_equity_m,
           f.total_debt_m, f.free_cash_flow_m, f.shares_m, f.dividend_per_share
    FROM restatements AS s
    JOIN fundamentals AS f ON f.ticker = s.ticker AND f.fiscal_year = s.fiscal_year
)
INSERT INTO filings (ticker, fiscal_year, received_on, document, revenue_m, ebitda_m, net_income_m,
                     total_assets_m, total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share)
SELECT CASE WHEN ticker <> 'ARDM' THEN ticker
            WHEN received_on < '2024-03-04' THEN 'AHL'
            WHEN received_on < '2025-06-02' THEN 'ARD'
            ELSE 'ARDM' END,
       fiscal_year, received_on, document, revenue_m, ebitda_m, net_income_m,
       total_assets_m, total_equity_m, total_debt_m, free_cash_flow_m, shares_m, dividend_per_share
FROM documents
ORDER BY received_on, ticker;

-- 3. The date the question is asked about. Every query reads it from here, so that it can be asked again
-- about any other day by changing one row.
CREATE TABLE parameters (
    as_of TEXT NOT NULL
);
INSERT INTO parameters (as_of) VALUES ('2026-10-30');
