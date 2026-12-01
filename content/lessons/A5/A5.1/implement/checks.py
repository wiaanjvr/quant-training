from qcheck import CheckFailed, check, expect

COLUMNS = ["ticker", "quantity", "average_cost", "market_value", "cost_basis", "unrealised_gain", "unrealised_return"]

# Written independently of the solution: the account is found through its key, and the return is
# computed as gain over cost.
REFERENCE = """
SELECT h.ticker AS ticker, h.quantity AS quantity, h.average_cost AS average_cost,
       h.market_value AS market_value,
       h.average_cost * h.quantity AS cost_basis,
       h.market_value - h.average_cost * h.quantity AS unrealised_gain,
       (h.market_value - h.average_cost * h.quantity) / (h.average_cost * h.quantity) AS unrealised_return
FROM holdings AS h
WHERE h.account_id IN (SELECT account_id FROM accounts WHERE client_id = 'C012' AND currency = 'USD')
ORDER BY h.market_value DESC
"""

# Computed with pandas from holdings.csv and accounts.csv, then checked by hand against the custodian's
# position list for ACC0053.
BY_HAND = [
    ("ELB", 89300, 54.977, 4977582.0, 4909446.1, 68135.9, 0.01387853),
    ("FEL", 38500, 92.5295, 3230535.0, 3562385.75, -331850.75, -0.09315408),
    ("VRC", 42530, 75.9122, 3142967.0, 3228545.866, -85578.866, -0.02650694),
    ("PNF", 58100, 23.65, 2631349.0, 1374065.0, 1257284.0, 0.91501057),
    ("WRH", 29300, 68.7807, 2134505.0, 2015274.51, 119230.49, 0.0591634),
    ("IRA", 20900, 78.6019, 1929697.0, 1642779.71, 286917.29, 0.17465354),
    ("OKG", 32300, 69.5672, 1820428.0, 2247020.56, -426592.56, -0.18984809),
    ("KSC", 9600, 67.87, 1583040.0, 651552.0, 931488.0, 1.42964491),
    ("KMP", 29500, 24.59, 1549635.0, 725405.0, 824230.0, 1.13623424),
    ("NGB", 5780, 254.9673, 1172473.0, 1473710.994, -301237.994, -0.20440778),
]
EXPECTED = {row[0]: row for row in BY_HAND}


def rows_by_ticker(s):
    """The player's rows keyed by ticker, once the shape is right."""
    if s.result is None:
        raise CheckFailed("Your script returned no rows. Its last statement should be the SELECT on `holdings`.")
    names = [c.lower() for c in s.result.columns]
    if names != COLUMNS:
        raise CheckFailed(
            f"This check needs the brief's seven columns first. Yours are ({', '.join(s.result.columns)}); "
            f"the brief asks for ({', '.join(COLUMNS)}). Name each computed column with `AS`."
        )
    return {row[0]: row for row in s.result.rows}


def number(value, what):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise CheckFailed(f"{what} should be a number, but it is {value!r}.")
    return value


@check("The columns are named and ordered as specified", concept="sql.select")
def columns(s):
    rows_by_ticker(s)


ACCOUNT_HINT = (
    " Client C012 has three accounts, in euros, sterling and dollars. Find the dollar one in `accounts` by "
    "`client_id` and `currency`, then filter `holdings` on that `account_id`."
)


@check("Only the positions of the Okafor trust's US dollar account", concept="sql.relational_model")
def right_account(s):
    got = rows_by_ticker(s)
    if len(s.result.rows) != len(EXPECTED):
        raise CheckFailed(
            f"Your query returned {len(s.result.rows)} rows; the account holds {len(EXPECTED)} positions." + ACCOUNT_HINT
        )
    if set(got) != set(EXPECTED):
        stray = sorted(set(got) - set(EXPECTED))
        raise CheckFailed(f"Your rows include {', '.join(stray)}, which that account does not hold." + ACCOUNT_HINT)


@check("cost_basis is quantity times average cost", concept="sql.select")
def cost_basis(s):
    got = rows_by_ticker(s)
    for ticker, want in EXPECTED.items():
        if ticker in got:
            expect.close(number(got[ticker][4], f"cost_basis for {ticker}"), want[4], tol=0.01, what=f"cost_basis for {ticker}")


@check("unrealised_gain is market value minus cost basis", concept="sql.select")
def gain(s):
    got = rows_by_ticker(s)
    for ticker, want in EXPECTED.items():
        if ticker in got:
            expect.close(number(got[ticker][5], f"unrealised_gain for {ticker}"), want[5], tol=0.01,
                         what=f"unrealised_gain for {ticker}")


@check("unrealised_return is a decimal share of the cost basis", concept="sql.select")
def return_decimal(s):
    got = rows_by_ticker(s)
    for ticker, want in EXPECTED.items():
        if ticker in got:
            value = number(got[ticker][6], f"unrealised_return for {ticker}")
            if abs(value - want[6]) > 0.0001:
                raise CheckFailed(
                    f"unrealised_return for {ticker} is {value!r}; it should be about {want[6]:.6f}. The return is "
                    "measured against what the position cost, not against what it is worth now, and the firm "
                    "writes it as a decimal: a 10% gain is 0.10, not 10."
                )


@check("Positions below cost show a negative gain and a negative return", category="edge", concept="sql.select")
def losses(s):
    got = rows_by_ticker(s)
    for ticker in ("FEL", "VRC", "OKG", "NGB"):
        if ticker in got:
            expect.true(
                number(got[ticker][5], ticker) < 0 and number(got[ticker][6], ticker) < 0,
                f"{ticker} is worth less than it cost, so its gain and return should be negative. Subtract the "
                "cost from the value, in that order, and keep the sign: a loss is information the client needs.",
            )


@check("Nothing is rounded", category="numerical", concept="sql.select")
def unrounded(s):
    got = rows_by_ticker(s)
    for ticker in ("VRC", "NGB"):
        if ticker in got:
            want = EXPECTED[ticker]
            for index, name, tol, coarse in ((4, "cost_basis", 1e-6, 0.01), (6, "unrealised_return", 1e-8, 0.0001)):
                value = number(got[ticker][index], f"{name} for {ticker}")
                if abs(value - want[index]) > coarse:
                    raise CheckFailed(f"{name} for {ticker} is not yet the right figure; another check explains why.")
                if abs(value - want[index]) > tol:
                    raise CheckFailed(
                        f"{name} for {ticker} is {value!r}, which looks rounded; the full figure is about "
                        f"{want[index]!r}. ROUND belongs in the report that shows a number, not in the query "
                        "that other calculations build on."
                    )


@check("Sorted by market value, largest first", concept="sql.select")
def sorted_by_value(s):
    got = rows_by_ticker(s)
    want = [row[0] for row in s.query(REFERENCE, fresh=True).rows]
    order = [row[0] for row in s.result.rows]
    if set(got) != set(want):
        raise CheckFailed("This check needs the right positions first; another check explains which.")
    if order != want:
        raise CheckFailed(
            f"Your rows come in the order {', '.join(order[:4])}, ...; it should begin {', '.join(want[:4])}, .... "
            "A table has no order of its own: ask for one with `ORDER BY market_value DESC`."
        )


@check("Every figure agrees with an independent calculation", concept="sql.select")
def reference(s):
    rows_by_ticker(s)
    s.expect_result(REFERENCE, ordered=True)


@check("The whole sheet matches the figures checked by hand", concept="sql.relational_model")
def by_hand(s):
    s.expect_result(rows=BY_HAND, columns=COLUMNS, ordered=True)
