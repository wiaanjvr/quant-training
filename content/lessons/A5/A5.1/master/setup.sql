-- The research restricted list, as Dev loaded it from Tobias's spreadsheet (one of the fourteen).
-- A restriction applies from `added` (inclusive) up to `lifted` (exclusive); `lifted` is NULL while the
-- restriction is in force. `ticker` is NULL where compliance withholds the company's name.
CREATE TABLE restricted_list (
    entry_id INTEGER PRIMARY KEY,
    ticker   TEXT REFERENCES securities (ticker),
    reason   TEXT NOT NULL,
    added    TEXT NOT NULL,
    lifted   TEXT
);

INSERT INTO restricted_list (entry_id, ticker, reason, added, lifted) VALUES
    (1,  'PNF', 'Inside information: capital raising',            '2025-06-02', '2025-07-14'),
    (2,  'ELB', 'A partner of the firm sits on the board',        '2025-03-03', NULL),
    (3,  NULL,  'Inside information: name withheld by compliance', '2026-05-11', '2026-06-22'),
    (4,  'CSM', 'Inside information: profit warning',             '2026-07-20', '2026-08-31'),
    (5,  'THB', 'Inside information: takeover approach',          '2026-08-03', '2026-10-05'),
    (6,  'PNF', 'The firm is advising on a bond issue',           '2026-09-14', NULL),
    (7,  'GRB', 'Inside information: results preview',            '2026-10-01', '2026-10-30'),
    (8,  'KSC', 'The firm is acting on a share placing',          '2026-10-12', '2026-11-06'),
    (9,  NULL,  'Inside information: name withheld by compliance', '2026-10-20', NULL),
    (10, 'MDO', 'Inside information: asset sale',                 '2026-10-30', NULL),
    (11, 'BKL', 'Research initiation in preparation',             '2026-11-09', NULL);
