-- Monthly net asset values per unit of the private funds some families hold, as the fund administrators
-- reported them. A correction never overwrites: it closes the version it replaces. Each row was the
-- firm's knowledge from known_from, inclusive, until known_to, exclusive; NULL known_to: still believed.
CREATE TABLE fund_navs (
    fund         TEXT NOT NULL,
    month_end    TEXT NOT NULL,
    nav_per_unit REAL NOT NULL,
    known_from   TEXT NOT NULL,
    known_to     TEXT,
    PRIMARY KEY (fund, month_end, known_from)
) STRICT;
INSERT INTO fund_navs VALUES
    ('Blackthorn Private Credit II', '2026-08-31', 1.0371, '2026-09-04', NULL),
    ('Blackthorn Private Credit II', '2026-09-30', 1.0412, '2026-10-02', '2026-10-20'),
    ('Blackthorn Private Credit II', '2026-09-30', 1.0398, '2026-10-20', NULL),
    ('Larchmere Infrastructure Partners', '2026-08-31', 1.2795, '2026-09-07', NULL),
    ('Larchmere Infrastructure Partners', '2026-09-30', 1.2900, '2026-10-01', '2026-10-05'),
    ('Larchmere Infrastructure Partners', '2026-09-30', 1.2870, '2026-10-05', NULL),
    ('Saltmarsh Real Estate Fund', '2026-08-31', 0.9702, '2026-09-10', '2026-09-24'),
    ('Saltmarsh Real Estate Fund', '2026-08-31', 0.9688, '2026-09-24', NULL),
    ('Saltmarsh Real Estate Fund', '2026-09-30', 0.9650, '2026-10-08', NULL),
    ('Tidemoor Growth Equity I', '2026-08-31', 1.5120, '2026-09-03', NULL),
    ('Tidemoor Growth Equity I', '2026-09-30', 1.5340, '2026-10-02', NULL);
