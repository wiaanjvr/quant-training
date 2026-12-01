# Database design, normalisation and data modelling

Two things went wrong this quarter, and no query was at fault. Marlowe Instruments changed its ticker from
MRL to MWI, and because every report joined prices to the list of securities by ticker, three years of
Marlowe's history vanished overnight. Then Kimber Paper restated its 2024 accounts, the loader wrote the new
figures over the old ones, and the investment committee's minutes now quote a net income of 341.95 million
that the database says never existed. Both are **design** faults: the tables had no place to keep a fact the
firm needed. This lesson is about building tables that do.

## One fact, one place

Tobias's research sheet keeps one row per company per fiscal year, and repeats everything else on each row:

| ticker | company | sector | analyst | analyst_email | fiscal_year | revenue_m |
|---|---|---|---|---|---|---|
| KMP | Kimber Paper | Basic Materials | Freya Halvorsen | freya.halvorsen@... | 2024 | 2472.85 |
| KMP | Kimber Paper | Materials | Freya Halvorsen | freya.halvorsen@... | 2025 | 2495.71 |

A fact stored in several places can disagree with itself. The three classic symptoms are **anomalies**:

| Anomaly | What happens in the sheet |
|---|---|
| Update | Kimber was reclassified, someone edited one row, and Kimber is now in two sectors |
| Insert | a newly covered company cannot be recorded until it has a fiscal year, so it gets a row of blanks |
| Delete | delete a company's last result and its name, sector and analyst go with it |

The **normal forms** are the cure, stated as rules about keys. The sheet's key is `(ticker, fiscal_year)`.

- **First normal form**: one value per cell and no repeating groups: no `revenue_2024` and `revenue_2025`
  columns, no comma-separated lists.
- **Second**: every other column depends on the *whole* key. `sector` depends on `ticker` alone, so it
  belongs in a `companies` table with one row per company.
- **Third**: no column depends on another non-key column. `analyst_email` depends on the analyst, not the
  company, so it belongs in an `analysts` table.

"The key, the whole key and nothing but the key." Joins put the pieces back together (A5.2), and because
each result points at exactly one company, the join cannot fan out. Reporting tables are often denormalised
on purpose (A5.11); the record the firm trusts should not be.

## Constraints: rules the database enforces

```sql
CREATE TABLE companies (
    ticker     TEXT NOT NULL PRIMARY KEY,
    name       TEXT NOT NULL,
    currency   TEXT NOT NULL CHECK (currency IN ('USD', 'GBP', 'EUR', 'ZAR')),
    analyst_id INTEGER NOT NULL REFERENCES analysts (analyst_id)
) STRICT;

CREATE TABLE annual_results (
    ticker      TEXT NOT NULL REFERENCES companies (ticker),
    fiscal_year INTEGER NOT NULL,
    revenue_m   REAL NOT NULL CHECK (revenue_m >= 0),
    PRIMARY KEY (ticker, fiscal_year)
) STRICT;
```

| Constraint | Refuses |
|---|---|
| `PRIMARY KEY` | a second row with the same key; the row's identity |
| `UNIQUE` | a repeated value in a column that is not the key, such as an email |
| `NOT NULL` | a missing value |
| `CHECK (...)` | a row for which the condition is false |
| `REFERENCES` (foreign key) | a reference to a row that does not exist, and deleting a row that is still referenced |

Validation code (A1.6) checks what one loader writes and says why it refused. A constraint checks every
writer, every time, including the colleague with a SQL prompt at six in the evening. You want both.

SQLite has five habits that PostgreSQL does not share:

- **Foreign keys are off by default**, per connection. `PRAGMA foreign_keys = ON;` must run on every new
  connection, outside a transaction (inside one it does nothing). The workstation does it for you; Python's
  `sqlite3` module does not.
- **Type affinity.** In an ordinary table a `REAL` column will store the text `'n/a'`, and
  `CHECK (revenue_m >= 0)` lets it through, because text sorts above every number. A `STRICT` table refuses
  it, as does `CHECK (typeof(revenue_m) = 'real')`.
- **A primary key that is not an integer accepts NULL** in an ordinary table, an old bug kept for
  compatibility. Write `NOT NULL`, or use `STRICT`.
- **No date type.** Store ISO text (`'2025-06-02'`), which sorts and compares correctly. `STRICT` tables
  will not accept `DATE` as a column type at all.
- **`ALTER TABLE` cannot add a constraint.** Design the rules first; changing them later means rebuilding the
  table.

By default a referenced row cannot be deleted. `ON DELETE CASCADE` would delete its children instead,
which is rarely what a record of research should do.

## Identifiers that outlive tickers: the security master

A ticker is a label the exchange lends a company. It changes after a rename or a merger, and it is reused:
nine months after Marlowe gave up MRL, Merrow Resources listed under it. A **security master** gives each
security the firm's own permanent number, and stores the tickers as a history:

```sql
CREATE TABLE tickers (
    security_id INTEGER NOT NULL REFERENCES securities (security_id),
    ticker      TEXT NOT NULL,
    valid_from  TEXT NOT NULL,
    valid_to    TEXT,                                   -- NULL: still in use
    PRIMARY KEY (ticker, valid_from),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
) STRICT;
```

Prices, holdings and fundamentals then refer to `security_id`, never to a ticker, and a ticker change becomes
two small edits to `tickers` that nothing else notices. Translating a ticker needs a date: join on the ticker
*and* the period, or a recycled ticker matches two securities and every row fans out.

## Effective dating

`valid_from` and `valid_to` make a **half-open** interval: the row applies from `valid_from` up to, but not
including, `valid_to`. One period then ends exactly where the next begins, with no gap and no overlap, and
"which ticker on day `d`" is

```sql
WHERE valid_from <= :d AND (valid_to IS NULL OR :d < valid_to)
```

A **partial unique index** enforces "at most one current row":

```sql
CREATE UNIQUE INDEX one_current_ticker ON tickers (security_id) WHERE valid_to IS NULL;
```

That a closed period never overlaps another cannot be written as a `CHECK`, which sees one row at a time. It
needs a trigger, or PostgreSQL's exclusion constraints. Until then, test for overlaps with a query.

## Two clocks: when it was true, and when we knew it

Kimber's fiscal year 2024 will always be 2024. What changed was the firm's knowledge of it. A
**point-in-time** table records that second clock:

| fiscal_year | basis | known_from | known_to | net_income_m |
|---|---|---|---|---|
| 2024 | as_reported | 2025-03-20 | 2025-11-04 | 341.95 |
| 2024 | restated | 2025-11-04 | NULL | 303.31 |

A restatement never overwrites anything: it closes the current version by setting its `known_to`, and adds a
new row. "What did we know on 24 April 2025?" is then the same half-open test on `known_from` and
`known_to`. A backtest that used 303.31 to buy Kimber in April 2025 would be using a number nobody had until
November: **look-ahead bias**, and it flatters every strategy that suffers from it.

## The caveat

Constraints check form, not truth. A schema can guarantee that every result has a company, a currency from
the list and a number where a number belongs; it cannot tell you the number is right. And a point-in-time
table faithfully reproduces what was known, errors included: that is its purpose.
