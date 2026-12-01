-- The trade approval chain: who each approver escalates to, and the largest trade each may approve alone.
CREATE TABLE approvers (
    person_id          TEXT PRIMARY KEY,
    name               TEXT NOT NULL,
    escalates_to       TEXT REFERENCES approvers (person_id),
    approval_limit_usd REAL NOT NULL
);
INSERT INTO approvers VALUES
    ('EV', 'Eleanor Vale',    NULL, 100000000),
    ('IS', 'Ingrid Solberg',  'EV',  25000000),
    ('TH', 'Tobias Harrow',   'EV',  10000000),
    ('ND', 'Naledi Dube',     'IS',   5000000),
    ('CL', 'Camille Laurent', 'TH',   2000000),
    ('DR', 'Dev Raman',       'ND',    250000),
    ('PN', 'Priya Nair',      'CL',    500000);
