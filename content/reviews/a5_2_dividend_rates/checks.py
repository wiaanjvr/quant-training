from qcheck import CheckFailed, check

COLUMNS = ["transaction_id", "ticker", "paid_per_share", "declared_per_share", "amount"]

# Independent of the solution: the fiscal year is derived from the payment date, and the declared figure
# is looked up with a scalar subquery.
REFERENCE = """
SELECT t.transaction_id AS transaction_id, t.ticker AS ticker, t.price AS paid_per_share,
       (SELECT f.dividend_per_share FROM fundamentals AS f
        WHERE f.ticker = t.ticker AND f.fiscal_year = CAST(substr(t.date, 1, 4) AS INTEGER) - 1) AS declared_per_share,
       t.amount AS amount
FROM transactions AS t
WHERE t.account_id = 'ACC0048' AND t.type = 'DIVIDEND' AND substr(t.date, 1, 4) = '2026'
ORDER BY t.transaction_id
"""

# Read off the account's dividend lines and the companies' FY2025 figures by hand.
BY_HAND = [
    ("T005153", "YRP", 4.6058, 4.6058, 126198.92),
    ("T005248", "KGN", 7.1448, 7.1448, 86452.08),
    ("T005279", "SRR", 15.6655, 15.6655, 137856.4),
    ("T005315", "BKL", 1.9484, 1.9484, 176914.72),
    ("T005350", "HVU", 17.7946, 17.7946, 186843.3),
    ("T005539", "CDG", 6.119, 6.119, 666971.0),
]


def shaped(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be a SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); Dev asked for ({', '.join(COLUMNS)}).")
    return s.result.rows


@check("Each dividend appears once", concept="sql.join_cardinality")
def once_each(s):
    ids = [row[0] for row in shaped(s)]
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise CheckFailed(
            f"Your query returned {len(ids)} rows; {repeated[0]} appears {ids.count(repeated[0])} times. `fundamentals` "
            "has one row per company per fiscal year, so joining on the ticker alone meets every year."
        )


@check("Each payment sits beside the fiscal 2025 declaration", concept="sql.join_cardinality")
def right_year(s):
    want = {row[0]: row[3] for row in BY_HAND}
    rows = shaped(s)
    if not rows:
        raise CheckFailed(
            "Your query returned no dividends. The join is an inner join, so a payment whose fiscal year has no row "
            "in `fundamentals` disappears; the 2026 payments relate to fiscal year 2025."
        )
    for row in rows:
        if row[0] in want and row[3] != want[row[0]]:
            raise CheckFailed(
                f"For {row[0]} ({row[1]}), `declared_per_share` is {row[3]!r}; the fiscal 2025 figure is {want[row[0]]!r}. "
                "A 2026 payment relates to fiscal year 2025."
            )


@check("Every 2026 dividend on the account, matching an independent query", concept="sql.inner_outer_joins")
def reference(s):
    shaped(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The rows match the ones read by hand", concept="sql.join_cardinality")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
