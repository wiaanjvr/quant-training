import re

from qcheck import CheckFailed, check

COLUMNS = ["account_id", "ticker", "exchange", "currency", "quantity", "close", "market_value"]

# Written independently of the solution: the primary listing is chosen in a scalar subquery per position.
REFERENCE = """
SELECT h.account_id AS account_id, h.ticker AS ticker, l.exchange AS exchange, l.currency AS currency,
       h.quantity AS quantity, p.close AS close, p.close * h.quantity AS market_value
FROM accounts AS a
JOIN holdings AS h ON h.account_id = a.account_id
JOIN listings AS l ON l.listing_id = (SELECT x.listing_id FROM listings AS x
                                      WHERE x.ticker = h.ticker AND x.is_primary = 1)
JOIN listing_prices AS p ON p.listing_id = l.listing_id
WHERE a.client_id = 'C023' AND p.date = '2026-10-30'
ORDER BY h.account_id, h.ticker
"""

# Computed with pandas from holdings.csv, accounts.csv, securities.csv and prices.csv: each position at its
# close in prices.csv on 2026-10-30, which is what the vendor's primary listing reports.
BY_HAND = [
    ('ACC0021', 'AVP', 'JSE', 'ZAR', 668000, 118.09, 78884120.0),
    ('ACC0021', 'BKL', 'JSE', 'ZAR', 786000, 82.56, 64892160.0),
    ('ACC0021', 'DNP', 'JSE', 'ZAR', 351000, 134.35, 47156850.0),
    ('ACC0021', 'KGN', 'JSE', 'ZAR', 344200, 216.51, 74522742.0),
    ('ACC0021', 'MSG', 'JSE', 'ZAR', 237158, 342.41, 81205270.78),
    ('ACC0021', 'SRR', 'JSE', 'ZAR', 180000, 184.3, 33174000.000000004),
    ('ACC0021', 'WRW', 'JSE', 'ZAR', 715000, 102.11, 73008650.0),
    ('ACC0021', 'YRP', 'JSE', 'ZAR', 267785, 159.37, 42676895.45),
    ('ACC0032', 'BWS', 'LSE', 'GBP', 70000, 10.59, 741300.0),
    ('ACC0032', 'CFA', 'LSE', 'GBP', 40000, 10.28, 411200.0),
    ('ACC0032', 'GRB', 'LSE', 'GBP', 64000, 10.8, 691200.0),
    ('ACC0032', 'GWC', 'LSE', 'GBP', 52000, 14.13, 734760.0),
    ('ACC0032', 'LWO', 'LSE', 'GBP', 54000, 8.38, 452520.00000000006),
    ('ACC0032', 'MDO', 'LSE', 'GBP', 87600, 8.11, 710436.0),
    ('ACC0032', 'STC', 'LSE', 'GBP', 91700, 10.82, 992194.0),
    ('ACC0032', 'TRS', 'LSE', 'GBP', 94000, 8.83, 830020.0),
    ('ACC0044', 'ALD', 'NYSE', 'USD', 8000, 66.43, 531440.0),
    ('ACC0044', 'ELB', 'NYSE', 'USD', 9300, 55.74, 518382.0),
    ('ACC0044', 'IRA', 'NYSE', 'USD', 6580, 92.33, 607531.4),
    ('ACC0044', 'KMP', 'NYSE', 'USD', 10190, 52.53, 535280.7),
    ('ACC0044', 'LDR', 'NYSE', 'USD', 14770, 66.87, 987669.9),
    ('ACC0044', 'LKD', 'NYSE', 'USD', 9340, 76.1, 710774.0),
    ('ACC0044', 'PNF', 'NYSE', 'USD', 16700, 45.29, 756343.0),
    ('ACC0044', 'QLN', 'NYSE', 'USD', 3360, 114.59, 385022.4),
    ('ACC0044', 'THB', 'NYSE', 'USD', 18400, 45.14, 830576.0),
    ('ACC0044', 'TMH', 'NYSE', 'USD', 8950, 39.45, 353077.5),
    ('ACC0044', 'VRC', 'NYSE', 'USD', 10770, 73.9, 795903.0000000001),
    ('ACC0044', 'WRH', 'NYSE', 'USD', 7500, 72.85, 546375.0),
]
POSITIONS = {(row[0], row[1]) for row in BY_HAND}

# Next month's feed: Mersey Grid (held by the family) gains a secondary listing in London.
ANOTHER_LISTING = [
    "INSERT INTO listings (listing_id, ticker, exchange, currency, is_primary) VALUES ('MSG.LSE', 'MSG', 'LSE', 'GBP', 0)",
    "INSERT INTO listing_prices (date, listing_id, close) VALUES ('2026-10-30', 'MSG.LSE', 15.62)",
    "INSERT INTO listings (listing_id, ticker, exchange, currency, is_primary) VALUES ('ALD.LSE', 'ALD', 'LSE', 'USD', 0)",
    "INSERT INTO listing_prices (date, listing_id, close) VALUES ('2026-10-30', 'ALD.LSE', 66.47)",
]


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the report.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(
            f"The report's columns have changed: yours are ({', '.join(s.result.columns)}); they should stay "
            f"({', '.join(COLUMNS)})."
        )
    return s.result.rows


def last_select(s):
    for statement in reversed(s.statements):
        bare = re.sub(r"--[^\n]*|/\*.*?\*/", " ", statement, flags=re.S).strip()
        if bare.lower().startswith(("select", "with")):
            return bare.rstrip().rstrip(";")
    raise CheckFailed("I could not find the report's SELECT statement.")


@check("The report keeps its seven columns", concept="sql.select")
def columns(s):
    shaped(s)


@check("Each position appears once", concept="sql.join_cardinality")
def once_each(s):
    keys = [(row[0], row[1]) for row in shaped(s)]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        account, ticker = repeated[0]
        copies = [row for row in s.result.rows if (row[0], row[1]) == repeated[0]]
        exchanges = ", ".join(str(row[2]) for row in copies)
        raise CheckFailed(
            f"The report has {len(keys)} rows for {len(POSITIONS)} positions: {ticker} in {account} appears "
            f"{len(copies)} times, once per exchange ({exchanges}). Look at what identifies a row of the table "
            "that joined it twice."
        )


@check("Every position the family holds is in the report", concept="sql.inner_outer_joins")
def all_positions(s):
    keys = {(row[0], row[1]) for row in shaped(s)}
    missing = sorted(POSITIONS - keys)
    if missing:
        account, ticker = missing[0]
        raise CheckFailed(
            f"{len(missing)} position{'s are' if len(missing) > 1 else ' is'} missing, for example {ticker} in "
            f"{account}. A fix that removes a whole exchange or a whole security hides the duplicate by losing "
            "real holdings."
        )
    extra = sorted(keys - POSITIONS)
    if extra:
        raise CheckFailed(f"The report includes {extra[0][1]} in {extra[0][0]}, which is not a position of the family.")


@check("Each position is priced on its primary listing", concept="sql.inner_outer_joins")
def primary_prices(s):
    want = {(row[0], row[1]): row for row in BY_HAND}
    for row in shaped(s):
        key = (row[0], row[1])
        if key in want and (row[2] != want[key][2] or row[5] != want[key][5]):
            raise CheckFailed(
                f"{row[1]} in {row[0]} is priced at {row[5]!r} on {row[2]}; its primary listing is on "
                f"{want[key][2]}, at {want[key][5]!r}."
            )


@check("Each account's total agrees with the holdings book to the cent", category="numerical", concept="se.assertions")
def reconciles(s):
    rows = shaped(s)
    book = s.query(
        "SELECT h.account_id, SUM(h.market_value) FROM holdings AS h JOIN accounts AS a ON a.account_id = h.account_id "
        "WHERE a.client_id = 'C023' GROUP BY h.account_id ORDER BY h.account_id", fresh=True).rows
    for account, total in book:
        report = sum(row[6] for row in rows if row[0] == account and isinstance(row[6], (int, float)))
        if abs(report - total) >= 0.005:
            raise CheckFailed(
                f"The report's market values for {account} add up to {report:,.2f}; `holdings` says {total:,.2f}, a "
                f"difference of {report - total:,.2f}. Find the rows that make up the difference."
            )


@check("The vendor's listings are left as delivered", category="quality", concept="sql.relational_model")
def vendor_data_untouched(s):
    for table in ("listings", "listing_prices"):
        mine = s.query(f"SELECT * FROM {table} ORDER BY 1, 2").rows
        delivered = s.query(f"SELECT * FROM {table} ORDER BY 1, 2", fresh=True).rows
        if mine != delivered:
            raise CheckFailed(
                f"Your script changed `{table}`. The second Blackwater listing is real: the shares do trade on two "
                "exchanges. Fix the query that misuses the data, not the data."
            )


@check("The report stays right when the vendor adds more secondary listings", category="edge", concept="sql.join_cardinality")
def other_listings(s):
    shaped(s)
    report = last_select(s)
    s.db.execute("SAVEPOINT next_month")
    try:
        for statement in ANOTHER_LISTING:
            s.db.execute(statement)
        mine = [tuple(row) for row in s.db.execute(report).fetchall()]
        want = [tuple(row) for row in s.db.execute(REFERENCE).fetchall()]
    finally:
        s.db.execute("ROLLBACK TO next_month")
        s.db.execute("RELEASE next_month")
    if len(mine) != len(want):
        raise CheckFailed(
            f"With secondary listings added for two more of the family's securities, your report returned {len(mine)} "
            f"rows instead of {len(want)}. The fix must work for any secondary listing, not just for Blackwater's "
            "exchange."
        )
    if mine != want:
        raise CheckFailed(
            "With secondary listings added for two more of the family's securities, some positions were priced on "
            "the wrong listing. The fix must choose the primary listing, whatever the other exchanges are."
        )


@check("The corrected report matches an independent query", concept="sql.join_cardinality")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The corrected report matches the valuation worked out in pandas", concept="sql.inner_outer_joins")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
