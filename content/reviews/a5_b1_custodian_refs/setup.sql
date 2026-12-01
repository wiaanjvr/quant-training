-- The custodian's references for the firm's accounts. When the custodian moved platforms on 2 March 2026 every
-- account was given a new reference, and from 1 June 2026 the freed reference VH-0007 was issued again, to
-- another account. Each reference names an account from valid_from, inclusive, until valid_to, exclusive.
CREATE TABLE custodian_refs (
    custodian_ref TEXT NOT NULL,
    account_id    TEXT NOT NULL,
    valid_from    TEXT NOT NULL,
    valid_to      TEXT,
    PRIMARY KEY (custodian_ref, valid_from)
) STRICT;
INSERT INTO custodian_refs (custodian_ref, account_id, valid_from, valid_to) VALUES
    ('VH-0007', 'ACC0012', '2019-04-01', '2026-03-02'),
    ('VH-0011', 'ACC0021', '2019-04-01', '2026-03-02'),
    ('VH-0019', 'ACC0034', '2020-09-14', '2026-03-02'),
    ('CX-55102', 'ACC0012', '2026-03-02', NULL),
    ('CX-55117', 'ACC0021', '2026-03-02', NULL),
    ('CX-55140', 'ACC0034', '2026-03-02', NULL),
    ('VH-0007', 'ACC0041', '2026-06-01', NULL);

-- The custodian's custody-fee lines for the first half of 2026, under the reference in use when each was booked.
CREATE TABLE custody_fees (
    line_id       INTEGER PRIMARY KEY,
    custodian_ref TEXT NOT NULL,
    booked_on     TEXT NOT NULL,
    amount        REAL NOT NULL   -- in the account's currency, negative: money out
) STRICT;
INSERT INTO custody_fees (custodian_ref, booked_on, amount) VALUES
    ('VH-0007', '2026-01-30', -412.50),
    ('VH-0011', '2026-01-30', -1280.00),
    ('VH-0019', '2026-01-30', -96.40),
    ('VH-0007', '2026-02-27', -415.10),
    ('VH-0011', '2026-02-27', -1275.35),
    ('VH-0019', '2026-02-27', -97.20),
    ('CX-55102', '2026-03-31', -420.80),
    ('CX-55117', '2026-03-31', -1301.15),
    ('CX-55140', '2026-03-31', -98.05),
    ('CX-55102', '2026-04-30', -418.25),
    ('CX-55117', '2026-04-30', -1296.70),
    ('CX-55140', '2026-04-30', -99.10),
    ('CX-55102', '2026-05-29', -421.60),
    ('CX-55117', '2026-05-29', -1310.45),
    ('CX-55140', '2026-05-29', -98.75),
    ('CX-55102', '2026-06-30', -419.90),
    ('CX-55117', '2026-06-30', -1304.20),
    ('CX-55140', '2026-06-30', -99.60),
    ('VH-0007', '2026-06-30', -2210.00);
