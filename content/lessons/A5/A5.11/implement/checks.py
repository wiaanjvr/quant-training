import re

from qcheck import CheckFailed, check, expect, short

COLUMNS = {
    "dim_date": ["date_key", "date", "year", "quarter", "month"],
    "dim_security": ["security_key", "ticker", "name", "sector", "currency"],
    "dim_client": ["client_key", "client_id", "name", "segment", "base_currency", "risk_profile", "adviser"],
    "dim_account": ["account_key", "account_id", "account_type", "currency", "opened"],
    "fact_transaction": [
        "transaction_id", "date_key", "account_key", "client_key", "security_key",
        "type", "quantity", "amount", "currency", "amount_usd",
    ],
}
FINAL = ["year", "segment", "dividends_usd", "fees_usd"]

# Written from the source tables only, independently of the star: the client comes from accounts, the
# rate from fx_rates with US dollars at 1.
REFERENCE = """
WITH converted AS (
    SELECT CAST(substr(t.date, 1, 4) AS INTEGER) AS year, c.segment, t.type,
           t.amount * IFNULL((SELECT usd_per_unit FROM fx_rates AS x WHERE x.date = t.date AND x.currency = t.currency), 1.0) AS usd
    FROM transactions AS t
    JOIN accounts AS a USING (account_id)
    JOIN clients AS c USING (client_id)
)
SELECT year, segment,
       TOTAL(CASE WHEN type = 'DIVIDEND' THEN usd END) AS dividends_usd,
       -TOTAL(CASE WHEN type = 'FEE' THEN usd END) AS fees_usd
FROM converted
GROUP BY year, segment
ORDER BY year, segment
"""

# Computed with pandas from transactions.csv, fx_rates.csv, accounts.csv and clients.csv.
BY_HAND = [
    (2023, "HNW", 0.0, 78769.0916),
    (2023, "UHNW", 0.0, 203289.9899),
    (2024, "HNW", 2355420.8362, 585367.648),
    (2024, "UHNW", 7021881.2579, 1369075.8845),
    (2025, "HNW", 3194313.1628, 843653.7819),
    (2025, "UHNW", 10070680.2123, 1807584.1795),
    (2026, "HNW", 3980536.6882, 777716.0641),
    (2026, "UHNW", 10889841.2616, 1593420.9977),
]
# Also from pandas: the sum of amount_usd for each account currency.
USD_BY_CURRENCY = {"EUR": 3687983.5116, "GBP": 2436885.2069, "USD": 9743070.8, "ZAR": 1234775.0827}

# Every fact joined back to its dimensions, as natural keys.
STAR_AS_SOURCE = """
SELECT f.transaction_id, d.date, a.account_id, c.client_id, s.ticker, f.type, f.quantity, f.amount, f.currency
FROM fact_transaction AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_account AS a ON a.account_key = f.account_key
JOIN dim_client AS c ON c.client_key = f.client_key
JOIN dim_security AS s ON s.security_key = f.security_key
ORDER BY f.transaction_id
"""
SOURCE = """
SELECT t.transaction_id, t.date, t.account_id, a.client_id, IFNULL(t.ticker, 'n/a'), t.type, t.quantity, t.amount, t.currency
FROM transactions AS t JOIN accounts AS a USING (account_id)
ORDER BY t.transaction_id
"""


def rows(s, sql, fresh=False):
    try:
        return s.query(sql, fresh=fresh).rows
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"I could not query your star: {exc}") from None


def star_ready(s):
    """The five tables exist with exactly the declared columns."""
    for table, wanted in COLUMNS.items():
        found = [row[1] for row in rows(s, f"PRAGMA table_info({table})")]
        if not found:
            raise CheckFailed(f"There is no table `{table}`. Keep the declarations from the starter and load them.")
        if [c.lower() for c in found] != wanted:
            raise CheckFailed(
                f"`{table}` has the columns ({', '.join(found)}); the interface declares ({', '.join(wanted)}). "
                "Keep the starter's CREATE TABLE statements as they are."
            )


def count(s, table):
    return rows(s, f"SELECT COUNT(*) FROM {table}")[0][0]


@check("dim_date: one row per business day, keyed by the date as an integer", concept="sql.star_schema",
       feedback="One row per distinct date in `prices`. The key is the date written as a number: "
       "`CAST(strftime('%Y%m%d', date) AS INTEGER)`. Year, quarter and month are integers too; "
       "in SQLite an integer divided by an integer is an integer, so `(month + 2) / 3` is the quarter.")
def date_dimension(s):
    star_ready(s)
    got = rows(s, "SELECT date_key, date, year, quarter, month FROM dim_date ORDER BY date")
    want = rows(s, """
        SELECT DISTINCT CAST(replace(date, '-', '') AS INTEGER), date, CAST(substr(date, 1, 4) AS INTEGER),
               CASE WHEN substr(date, 6, 2) <= '03' THEN 1 WHEN substr(date, 6, 2) <= '06' THEN 2
                    WHEN substr(date, 6, 2) <= '09' THEN 3 ELSE 4 END,
               CAST(substr(date, 6, 2) AS INTEGER)
        FROM prices ORDER BY date""", fresh=True)
    if len(got) != len(want):
        raise CheckFailed(f"`dim_date` has {len(got)} rows; `prices` has {len(want)} business days.")
    for row, expected in zip(got, want):
        if tuple(row) != tuple(expected):
            raise CheckFailed(f"The row for {expected[1]} is {short(tuple(row))}; it should be {short(tuple(expected))}.")


@check("dim_security: every security once, plus the unknown member with key 0", concept="sql.star_schema",
       feedback="The unknown member is a real row: `(0, 'n/a', 'Not applicable', 'Not applicable', 'n/a')`. "
       "Insert it with its key given, then the 60 securities with the key left out.")
def security_dimension(s):
    star_ready(s)
    unknown = rows(s, "SELECT security_key, ticker, name, sector, currency FROM dim_security WHERE security_key = 0")
    expect.true(
        unknown == [(0, "n/a", "Not applicable", "Not applicable", "n/a")],
        f"`dim_security` should have the unknown member (0, 'n/a', 'Not applicable', 'Not applicable', 'n/a'); "
        f"key 0 holds {short(unknown[0]) if unknown else 'nothing'}.",
    )
    got = rows(s, "SELECT ticker, name, sector, currency FROM dim_security WHERE security_key <> 0 ORDER BY ticker")
    want = rows(s, "SELECT ticker, name, sector, currency FROM securities ORDER BY ticker", fresh=True)
    expect.true(len(got) == len(want), f"`dim_security` has {len(got)} securities besides the unknown member; there are {len(want)}.")
    for row, expected in zip(got, want):
        if tuple(row) != tuple(expected):
            raise CheckFailed(f"The row for {expected[0]} is {short(tuple(row))}; `securities` says {short(tuple(expected))}.")


@check("dim_client and dim_account: one row per client and per account, attributes as in the source",
       concept="sql.star_schema")
def client_and_account(s):
    star_ready(s)
    pairs = (
        ("dim_client", "client_id, name, segment, base_currency, risk_profile, adviser", "clients"),
        ("dim_account", "account_id, account_type, currency, opened", "accounts"),
    )
    for table, columns, source in pairs:
        first = columns.split(",")[0]
        got = rows(s, f"SELECT {columns} FROM {table} ORDER BY {first}")
        want = rows(s, f"SELECT {columns} FROM {source} ORDER BY {first}", fresh=True)
        expect.true(len(got) == len(want), f"`{table}` has {len(got)} rows; `{source}` has {len(want)}.")
        for row, expected in zip(got, want):
            if tuple(row) != tuple(expected):
                raise CheckFailed(f"In `{table}`, {short(tuple(row))} should be {short(tuple(expected))}.")


@check("The fact's grain: exactly one row per transaction", concept="sql.star_schema",
       feedback="The grain is one row per transaction: 6,166 rows, each `transaction_id` once. Fewer usually "
       "means an inner join that found no match (a deposit has no ticker; a dollar has no row in `fx_rates`); "
       "more means a join that matched twice.")
def grain(s):
    star_ready(s)
    total = count(s, "fact_transaction")
    cash = rows(s, "SELECT COUNT(*) FROM transactions WHERE ticker IS NULL", fresh=True)[0][0]
    usd = rows(s, "SELECT COUNT(*) FROM transactions WHERE currency = 'USD'", fresh=True)[0][0]
    if total == 6166 - cash:
        raise CheckFailed(
            f"`fact_transaction` has {total} rows: the {cash} cash movements are missing. They have no ticker, "
            "so an inner join to `dim_security` drops them. Point them at the unknown member instead."
        )
    if total == 6166 - usd:
        raise CheckFailed(
            f"`fact_transaction` has {total} rows: the {usd} US dollar transactions are missing. `fx_rates` has no "
            "rows for USD, so an inner join to it drops every dollar row."
        )
    expect.true(total == 6166, f"`fact_transaction` has {total} rows; there are 6,166 transactions.")
    missing = rows(s, "SELECT COUNT(*) FROM transactions WHERE transaction_id NOT IN (SELECT transaction_id FROM fact_transaction)")[0][0]
    expect.true(missing == 0, f"{missing} transactions have no row in `fact_transaction`.")


@check("Every fact finds all four dimension rows with an inner join", category="edge", concept="sql.star_schema",
       feedback="A fact whose key has no dimension row disappears from every inner join. Cash movements "
       "point at the unknown member, key 0, never at NULL or at a key that does not exist.")
def joins_lose_nothing(s):
    star_ready(s)
    joined = rows(s, """
        SELECT COUNT(*) FROM fact_transaction AS f
        JOIN dim_date AS d ON d.date_key = f.date_key
        JOIN dim_account AS a ON a.account_key = f.account_key
        JOIN dim_client AS c ON c.client_key = f.client_key
        JOIN dim_security AS s ON s.security_key = f.security_key""")[0][0]
    total = count(s, "fact_transaction")
    expect.true(total > 0, "`fact_transaction` is empty.")
    expect.true(joined == total, f"Joined to its four dimensions, the fact keeps {joined} of its {total} rows.")
    cash = rows(s, "SELECT COUNT(*) FROM fact_transaction WHERE type IN ('DEPOSIT', 'WITHDRAWAL', 'FEE') AND security_key = 0")[0][0]
    expect.true(cash == 1655, f"{cash} cash movements point at the unknown member; all 1,655 should.")


@check("Each key leads back to the transaction's own date, account, client and security", concept="sql.star_schema",
       feedback="Look up each surrogate key by the natural key of the same transaction: the date in `dim_date`, the "
       "account in `dim_account`, the account's client (through `accounts`) in `dim_client`, the ticker in "
       "`dim_security`. A key copied from the wrong join, or numbered by position, leads to someone else's row.")
def keys_lead_back(s):
    star_ready(s)
    got = rows(s, STAR_AS_SOURCE)
    want = rows(s, SOURCE, fresh=True)
    expect.true(len(got) == len(want), f"Joined back to its dimensions the fact has {len(got)} rows; there are {len(want)} transactions.")
    names = ["transaction_id", "date", "account_id", "client_id", "ticker", "type", "quantity", "amount", "currency"]
    for row, expected in zip(got, want):
        if tuple(row) != tuple(expected):
            wrong = next(n for n, a, b in zip(names, row, expected) if a != b)
            raise CheckFailed(
                f"Transaction {expected[0]}: through its keys the star says {wrong} is {row[names.index(wrong)]!r}; "
                f"the source says {expected[names.index(wrong)]!r}."
            )


@check("amount_usd converts at the day's rate and leaves dollars alone", category="numerical", concept="sql.star_schema",
       feedback="Multiply by `usd_per_unit` from `fx_rates` for the transaction's date and currency. US dollars "
       "have no rate in the table: their rate is 1.0.")
def usd_amounts(s):
    star_ready(s)
    if count(s, "fact_transaction") != 6166:
        raise CheckFailed("This check needs every transaction in the fact first; the grain check explains what is missing.")
    unchanged = rows(s,"SELECT COUNT(*) FROM fact_transaction WHERE currency = 'USD' AND abs(amount_usd - amount) > 1e-9")[0][0]
    expect.true(unchanged == 0, f"{unchanged} US dollar facts have an `amount_usd` different from `amount`.")
    totals = dict(rows(s, "SELECT currency, SUM(amount_usd) FROM fact_transaction GROUP BY currency"))
    for currency, want in USD_BY_CURRENCY.items():
        got = totals.get(currency)
        if got is None:
            raise CheckFailed(f"There are no {currency} facts.")
        if abs(got - want) > 0.01:
            local = rows(s, f"SELECT SUM(amount) FROM fact_transaction WHERE currency = '{currency}'")[0][0]
            hint = " That is the total in the original currency: the conversion is missing." if local is not None and abs(got - local) < 0.01 else ""
            raise CheckFailed(f"The {currency} facts add up to {got:,.2f} in `amount_usd`; they should add up to {want:,.2f}.{hint}")


@check("The partners' question is answered from the star", category="quality", concept="sql.star_schema",
       feedback="The point of the star is that the question is asked of the fact and its dimensions: "
       "`fact_transaction` joined to `dim_date` and `dim_client`.")
def asked_of_the_star(s):
    star_ready(s)
    bare = [re.sub(r"--[^\n]*|/\*.*?\*/", " ", st, flags=re.S).strip().lower() for st in s.statements]
    selects = [st for st in bare if st.startswith(("select", "with"))]
    expect.true(bool(selects), "Finish with a SELECT.")
    last = selects[-1]
    expect.true(
        "fact_transaction" in last and "dim_date" in last and "dim_client" in last,
        "Your final query should read `fact_transaction` with `dim_date` and `dim_client`, not the source tables.",
    )


@check("Dividends and fees by year and segment agree with an independent calculation", concept="sql.group_by",
       feedback="Group the fact by `year` and `segment` from the dimensions, add up `amount_usd` for dividends, "
       "and for fees add it up and turn the sign round: fees are stored as negative amounts.")
def final_query(s):
    s.expect_result(REFERENCE, ordered=True, tol=0.01)


@check("The eight rows match the figures checked with pandas", concept="sql.group_by")
def final_by_hand(s):
    s.expect_result(rows=BY_HAND, columns=FINAL, ordered=True, tol=0.01)
