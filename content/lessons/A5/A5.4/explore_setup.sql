-- The family register: households, the trusts, companies and partnerships they own, and the accounts those
-- entities hold at the firm. Typed in by Client Advisory from trust deeds and share registers.

CREATE TABLE entities (
    entity_id     TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    kind          TEXT NOT NULL
                  CHECK (kind IN ('household', 'trust', 'foundation', 'estate', 'company', 'partnership')),
    base_currency TEXT CHECK (base_currency IN ('USD', 'GBP', 'EUR', 'ZAR'))  -- households only
);

-- owner_id holds `percent` per cent of owned_id: a shareholding, or a beneficial interest in a trust.
CREATE TABLE ownership (
    owner_id TEXT NOT NULL REFERENCES entities (entity_id),
    owned_id TEXT NOT NULL REFERENCES entities (entity_id),
    percent  REAL NOT NULL CHECK (percent > 0 AND percent <= 100),
    PRIMARY KEY (owner_id, owned_id)
);

-- Which entity is the legal holder of each account. An account has exactly one holder.
CREATE TABLE entity_accounts (
    account_id TEXT PRIMARY KEY REFERENCES accounts (account_id),
    entity_id  TEXT NOT NULL REFERENCES entities (entity_id)
);

INSERT INTO entities VALUES
    ('OKF', 'Okafor household',               'household',   'USD'),
    ('OFT', 'Okafor Family Trust',            'trust',       NULL),
    ('OET', 'Okafor Education Trust',         'trust',       NULL),
    ('ADZ', 'Adaeze Holdings Ltd',            'company',     NULL),
    ('IKG', 'Ikenga Capital Ltd',             'company',     NULL),
    ('LLI', 'Lagos Lane Investments Ltd',     'company',     NULL),
    ('RPS', 'Ridgeway Property SPV Ltd',      'company',     NULL),
    ('MBP', 'Mbeki Partners LLP',             'partnership', NULL),
    ('LDQ', 'Lindqvist household',            'household',   'EUR'),
    ('LFN', 'Lindqvist Foundation',           'foundation',  NULL),
    ('LES', 'Lindqvist Estate',               'estate',      NULL),
    ('HRT', 'Hartwell household',             'household',   'GBP'),
    ('HFO', 'Hartwell Family Office Ltd',     'company',     NULL),
    ('HVL', 'Hartwell Ventures LLP',          'partnership', NULL);

INSERT INTO ownership VALUES
    ('OKF', 'OFT', 100),
    ('OKF', 'OET', 100),
    ('OFT', 'ADZ', 100),
    ('OFT', 'IKG', 50),
    ('OET', 'IKG', 50),
    ('ADZ', 'LLI', 75),
    ('MBP', 'LLI', 25),
    ('LLI', 'RPS', 60),
    ('OFT', 'HVL', 20),
    ('LDQ', 'LFN', 100),
    ('LDQ', 'LES', 50),
    ('HRT', 'HFO', 100),
    ('HFO', 'HVL', 40);

-- Two accounts opened on 1 October 2026 for the Okafor companies. Their shares were transferred in from the
-- previous manager, so the accounts have holdings but no cash movements yet.
INSERT INTO accounts VALUES
    ('ACC0073', 'C012', 'discretionary', 'USD', '2026-10-01'),
    ('ACC0074', 'C012', 'discretionary', 'ZAR', '2026-10-01');

INSERT INTO holdings VALUES
    ('ACC0073', 'EMW', 30000, 58.4120, 1957800.00),
    ('ACC0073', 'LDR', 25000, 61.0350, 1671750.00),
    ('ACC0073', 'THB', 40000, 47.2210, 1805600.00),
    ('ACC0073', 'KSC', 6000, 141.8800, 989400.00),
    ('ACC0074', 'AMM', 60000, 182.5500, 11875200.00),
    ('ACC0074', 'DNP', 80000, 121.4000, 10748000.00),
    ('ACC0074', 'HVU', 30000, 301.7700, 10446900.00);

INSERT INTO entity_accounts VALUES
    ('ACC0053', 'OFT'),
    ('ACC0027', 'OET'),
    ('ACC0026', 'ADZ'),
    ('ACC0073', 'IKG'),
    ('ACC0074', 'RPS'),
    ('ACC0051', 'LFN'),
    ('ACC0061', 'LFN'),
    ('ACC0017', 'LES'),
    ('ACC0001', 'HFO'),
    ('ACC0052', 'HFO'),
    ('ACC0002', 'HVL');
