-- The firm's fee schedule, with every change: annual rates in basis points, valid from valid_from,
-- inclusive, until valid_to, exclusive. NULL valid_to: still in force.
CREATE TABLE fee_schedule (
    segment      TEXT NOT NULL,
    account_type TEXT NOT NULL,
    rate_bps     INTEGER NOT NULL,
    valid_from   TEXT NOT NULL,
    valid_to     TEXT,
    PRIMARY KEY (segment, account_type, valid_from)
) STRICT;
INSERT INTO fee_schedule VALUES
    ('HNW', 'discretionary', 110, '2021-01-04', '2023-10-02'),
    ('HNW', 'discretionary', 100, '2023-10-02', '2027-01-01'),
    ('HNW', 'discretionary', 95, '2027-01-01', NULL),
    ('HNW', 'advisory', 65, '2021-01-04', NULL),
    ('HNW', 'trust', 85, '2021-01-04', '2023-10-02'),
    ('HNW', 'trust', 80, '2023-10-02', NULL),
    ('UHNW', 'discretionary', 75, '2021-01-04', '2023-10-02'),
    ('UHNW', 'discretionary', 70, '2023-10-02', '2027-01-01'),
    ('UHNW', 'discretionary', 65, '2027-01-01', NULL),
    ('UHNW', 'advisory', 45, '2021-01-04', NULL),
    ('UHNW', 'trust', 55, '2021-01-04', '2027-01-01'),
    ('UHNW', 'trust', 50, '2027-01-01', NULL);
