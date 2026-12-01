from qcheck import CheckFailed, check, expect

COLUMNS = ["year", "currency", "dividends", "fees", "net_flows"]

# Written independently of the solution: FILTER clauses, TOTAL() and substr() for the year.
REFERENCE = """
SELECT substr(t.date, 1, 4) AS year, a.currency,
       ROUND(TOTAL(t.amount) FILTER (WHERE t.type = 'DIVIDEND'), 2) AS dividends,
       ROUND(-TOTAL(t.amount) FILTER (WHERE t.type = 'FEE'), 2) AS fees,
       ROUND(TOTAL(t.amount) FILTER (WHERE t.type IN ('DEPOSIT', 'WITHDRAWAL')), 2) AS net_flows
FROM transactions t JOIN accounts a USING (account_id)
GROUP BY 1, 2
ORDER BY 1, 2
"""

# Computed with pandas from transactions.csv and accounts.csv (masks per type, groupby year and currency).
BY_HAND_2023_2024 = {
    ("2023", "USD"): (0.0, 125993.67, 128316000.0),
    ("2023", "ZAR"): (0.0, 459991.09, 426750000.0),
    ("2024", "GBP"): (1976187.1, 311735.9, 6459200.0),
    ("2025", "GBP"): (2197630.05, 365131.95, -2131000.0),
}


def rows(s):
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the grouped SELECT.")
    if [c.lower() for c in s.result.columns] != COLUMNS:
        raise CheckFailed(f"Your columns are ({', '.join(s.result.columns)}); the brief asks for ({', '.join(COLUMNS)}).")
    return {(str(r[0]), r[1]): r for r in s.result.rows}


def row_for(got, key):
    if key not in got:
        raise CheckFailed(f"There is no row for {key[0]} {key[1]}. Is `year` text such as '2024'?")
    return got[key]


@check(
    "dividends sums only dividends, and a year without any shows 0.0",
    concept="sql.conditional_aggregation",
    feedback="Put the type test inside the SUM, with ELSE 0: the firm's data starts in November 2023 and no "
    "dividend was paid until 2024, so the 2023 rows must read 0.0, not NULL.",
)
def dividends(s):
    got = rows(s)
    for key, (want, _, _) in BY_HAND_2023_2024.items():
        value = row_for(got, key)[2]
        if value is None:
            raise CheckFailed(f"`dividends` for {key[0]} {key[1]} is NULL; there were none, so it should be 0.0.")
        expect.close(value, want, tol=0.011, what=f"dividends for {key[0]} {key[1]}")


@check(
    "fees is what was charged, as a positive amount; net_flows keeps its sign",
    concept="sql.conditional_aggregation",
    feedback="Fee amounts are negative in the ledger (cash leaves the account), so negate their sum. Deposits and "
    "withdrawals go into one column together, and 2025 in sterling is negative because more left than arrived.",
)
def fees_and_flows(s):
    got = rows(s)
    for key, (_, fees, flows) in BY_HAND_2023_2024.items():
        row = row_for(got, key)
        expect.close(row[3], fees, tol=0.011, what=f"fees for {key[0]} {key[1]}")
        expect.close(row[4], flows, tol=0.011, what=f"net_flows for {key[0]} {key[1]}")


@check("One row per year and currency, sorted by year then currency", concept="sql.group_by")
def whole(s):
    rows(s)
    s.expect_result(REFERENCE, ordered=True)
