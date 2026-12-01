import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

AS_AT = "2026-10-30"
BOOK_COLUMNS = ["account_id", "client_id", "ticker", "sector", "currency", "base_currency", "market_value", "value_base"]
EXPOSURE_COLUMNS = ["client_id", "currency", "value_base", "weight"]
OUTSIDE_COLUMNS = ["client_id", "name", "base_currency", "outside_weight"]

CONVERSION = (
    "A holding worth `market_value` in currency c is worth `market_value x rate[c] / rate[base]` in the "
    "family's base currency, where each rate is US dollars per unit. The rates file has no USD row: "
    "without `\"USD\": 1.0`, `map` gives every US holding NaN, which `sum` then skips silently, and an inner "
    "merge drops them altogether."
)


def label(value):
    if isinstance(value, pd.DataFrame):
        return "<DataFrame>"
    if isinstance(value, pd.Series):
        return "<Series>"
    if isinstance(value, dict):
        return "<dict>"
    return repr(value)


def call(s, name, *args):
    """Call the player's function with copies of the arguments; a failure names the call readably."""
    function = s.fn(name)
    try:
        return function(*[arg.copy() if isinstance(arg, (pd.Series, pd.DataFrame, dict)) else arg for arg in args])
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        text = f"{name}({', '.join(label(arg) for arg in args)})"
        raise CheckFailed(f"`{text}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def frame_result(value, what, columns):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    if list(value.columns) != columns:
        raise CheckFailed(f"The columns of `{what}` should be exactly {columns}, in that order; they are {list(value.columns)}.")
    return value


# ---- independent reference: csv and dicts ------------------------------------------------------------
def read_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def reference_rates(date=AS_AT):
    rates = {row["currency"]: float(row["usd_per_unit"]) for row in read_rows("fx_rates.csv") if row["date"] == date}
    rates["USD"] = 1.0
    return rates


def reference_book():
    rates = reference_rates()
    security = {row["ticker"]: row for row in read_rows("securities.csv")}
    owner = {row["account_id"]: row["client_id"] for row in read_rows("accounts.csv")}
    base = {row["client_id"]: row["base_currency"] for row in read_rows("clients.csv")}
    rows = []
    for row in read_rows("holdings.csv"):
        client = owner[row["account_id"]]
        currency = security[row["ticker"]]["currency"]
        value = float(row["market_value"])
        rows.append(
            {
                "account_id": row["account_id"],
                "client_id": client,
                "ticker": row["ticker"],
                "sector": security[row["ticker"]]["sector"],
                "currency": currency,
                "base_currency": base[client],
                "market_value": value,
                "value_base": value * rates[currency] / rates[base[client]],
            }
        )
    return rows


def tables():
    return tuple(pd.read_csv(name) for name in ["holdings.csv", "securities.csv", "accounts.csv", "clients.csv", "fx_rates.csv"])


def book_frame():
    return pd.DataFrame(reference_book(), columns=BOOK_COLUMNS)


# ---- rates_as_at ----------------------------------------------------------------------------------
@check(
    "rates_as_at: the four rates on 30 October, USD included",
    concept="ds.pandas_filtering",
    feedback="Keep the rows whose `date` equals the date with a boolean mask, build a dict from the two "
    "columns, and add `\"USD\": 1.0`, because the file only lists the other currencies against the dollar.",
)
def rates(s):
    *_, fx_rates = tables()
    what = f'rates_as_at(fx_rates, "{AS_AT}")'
    result = call(s, "rates_as_at", fx_rates, AS_AT)
    expect.is_type(result, dict, what=what)
    expected = reference_rates()
    expect.equal(sorted(result), sorted(expected), what=f"sorted({what})")
    for currency, rate in expected.items():
        expect.close(float(result[currency]), rate, tol=1e-12, what=f'{what}["{currency}"]')


@check(
    "rates_as_at refuses a date with no rates",
    category="edge",
    concept="ds.pandas_filtering",
    feedback="A Saturday has no rates. An empty selection is not an error by itself: test whether any rows "
    "were found and raise `ValueError` with the date in the message, or the next step converts at a rate "
    "that does not exist.",
)
def rates_missing(s):
    *_, fx_rates = tables()
    error = expect.raises(ValueError, s.fn("rates_as_at"), fx_rates, "2026-10-31", what='rates_as_at(fx_rates, "2026-10-31")')
    expect.true("2026-10-31" in str(error), f"The ValueError says {str(error)!r}; it should name the date, 2026-10-31.")


# ---- family_book ----------------------------------------------------------------------------------
@check(
    "family_book: one row per holding, in order, with the eight columns",
    concept="ds.pandas_merge",
    feedback="Three many-to-one joins: holdings to securities on `ticker`, to accounts on `account_id`, to "
    "clients on `client_id`, each with `how=\"left\"` so that no holding can vanish. Fewer than 607 rows "
    "means an inner join lost holdings (a rates table without USD loses every dollar holding); more means "
    "a right-hand key repeats. Select only the columns each join needs, or `currency` arrives twice as "
    "`currency_x` and `currency_y`.",
)
def book_rows(s):
    holdings, securities, accounts, clients, _ = tables()
    what = "family_book(holdings, securities, accounts, clients, rates)"
    book = frame_result(call(s, "family_book", holdings, securities, accounts, clients, reference_rates()), what, BOOK_COLUMNS)
    expect.equal(len(book), 607, what=f"len({what})")
    expected = reference_book()
    expect.equal(list(book["ticker"]), [row["ticker"] for row in expected], what=f"the tickers of {what}, in order")
    expect.equal(list(book["client_id"]), [row["client_id"] for row in expected], what=f"the client_id column of {what}")
    expect.equal(list(book["base_currency"]), [row["base_currency"] for row in expected], what=f"the base_currency column of {what}")


@check(
    "family_book: each holding converted to its family's base currency",
    category="numerical",
    concept="ds.pandas_series",
    feedback=CONVERSION,
)
def book_values(s):
    holdings, securities, accounts, clients, _ = tables()
    what = "family_book(holdings, securities, accounts, clients, rates)"
    book = frame_result(call(s, "family_book", holdings, securities, accounts, clients, reference_rates()), what, BOOK_COLUMNS)
    expect.equal(len(book), 607, what=f"len({what})")
    for position, row in enumerate(reference_book()):
        actual = book["value_base"].iloc[position]
        where = f"value_base for {row['ticker']} in {row['account_id']} ({row['currency']} for a {row['base_currency']} family)"
        if pd.isna(actual):
            raise CheckFailed(f"The {where} is NaN; it should be {row['value_base']:,.2f}.")
        expect.close(float(actual), row["value_base"], tol=1e-6, rel=1e-12, what=f"the {where}")


@check(
    "family_book reconciles: the market value in each currency equals the holdings book's",
    category="numerical",
    concept="ds.pandas_merge",
    feedback="Add up `market_value` by listing currency in your book and in `holdings.csv` joined to nothing "
    "but the master. If they differ, a join lost holdings (an inner join, or a missing USD rate) or "
    "repeated them (a right-hand table whose keys repeat).",
)
def book_reconciles(s):
    holdings, securities, accounts, clients, _ = tables()
    book = frame_result(
        call(s, "family_book", holdings, securities, accounts, clients, reference_rates()),
        "family_book(holdings, securities, accounts, clients, rates)",
        BOOK_COLUMNS,
    )
    expected = {}
    for row in reference_book():
        expected[row["currency"]] = expected.get(row["currency"], 0.0) + row["market_value"]
    got = {}
    for currency, value in zip(book["currency"], book["market_value"]):
        got[currency] = got.get(currency, 0.0) + float(value)
    for currency, total in sorted(expected.items()):
        expect.close(got.get(currency, 0.0), total, tol=0.005, what=f"the total market value in {currency} in your book")


# ---- currency_exposure ----------------------------------------------------------------------------
@check(
    "currency_exposure: one row per family and currency, weights summing to one in each family",
    concept="ds.pandas_groupby",
    feedback="Group by both `client_id` and `currency` for the values, then divide by each family's total, "
    "which `groupby(\"client_id\")[\"value_base\"].transform(\"sum\")` puts on every row. A weight that "
    "divides by the whole column's total is a share of the firm, not of the family.",
)
def exposure(s):
    book = book_frame()
    what = "currency_exposure(book)"
    table = frame_result(call(s, "currency_exposure", book), what, EXPOSURE_COLUMNS)
    expected, family = {}, {}
    for row in reference_book():
        key = (row["client_id"], row["currency"])
        expected[key] = expected.get(key, 0.0) + row["value_base"]
        family[row["client_id"]] = family.get(row["client_id"], 0.0) + row["value_base"]
    expect.equal(len(table), len(expected), what=f"len({what})")
    sums = {}
    for client, currency, value, weight in zip(table["client_id"], table["currency"], table["value_base"], table["weight"]):
        key = (client, currency)
        expect.true(key in expected, f"`{what}` has a row for {key}, which the book does not hold.")
        expect.close(float(value), expected[key], tol=1e-6, rel=1e-12, what=f"the value_base for {key}")
        expect.close(float(weight), expected[key] / family[client], tol=1e-12, what=f"the weight for {key}")
        sums[client] = sums.get(client, 0.0) + float(weight)
    for client, total in sums.items():
        expect.close(total, 1.0, tol=1e-9, what=f"the sum of {client}'s weights")


@check(
    "currency_exposure: sorted by family, then by weight, largest first",
    concept="ds.pandas_sorting",
    feedback="`sort_values([\"client_id\", \"weight\"], ascending=[True, False], ignore_index=True)`.",
)
def exposure_order(s):
    table = frame_result(call(s, "currency_exposure", book_frame()), "currency_exposure(book)", EXPOSURE_COLUMNS)
    rows = list(zip(table["client_id"], table["weight"]))
    for position, (earlier, later) in enumerate(zip(rows, rows[1:])):
        if earlier[0] > later[0] or (earlier[0] == later[0] and earlier[1] < later[1]):
            raise CheckFailed(f"Rows {position} and {position + 1} of `currency_exposure(book)` are out of order: {earlier} then {later}.")
    expect.equal(list(table.index), list(range(len(table))), what="list(currency_exposure(book).index)")


# ---- outside_base ---------------------------------------------------------------------------------
@check(
    "outside_base: every family, its share outside its base currency, largest first",
    concept="fin.portfolio_weights",
    feedback="Filtering the book to foreign holdings before grouping loses every family that has none, and "
    "a left join brings them back as NaN. Either keep every row and add `value_base` only where the "
    "currency differs from the base (a boolean Series times the values), or fill those NaN with 0.0, "
    "which is what they mean here.",
)
def outside(s):
    _, _, _, clients, _ = tables()
    what = "outside_base(book, clients)"
    table = frame_result(call(s, "outside_base", book_frame(), clients), what, OUTSIDE_COLUMNS)
    outside_value, total = {}, {}
    for row in reference_book():
        total[row["client_id"]] = total.get(row["client_id"], 0.0) + row["value_base"]
        if row["currency"] != row["base_currency"]:
            outside_value[row["client_id"]] = outside_value.get(row["client_id"], 0.0) + row["value_base"]
    expected = sorted(((-outside_value.get(c, 0.0) / t, c) for c, t in total.items()))
    expect.equal(len(table), 41, what=f"len({what})")
    expect.equal(list(table["client_id"]), [c for _, c in expected], what=f"the families of {what}, in order")
    for position, (negative, client) in enumerate(expected):
        actual = table["outside_weight"].iloc[position]
        if pd.isna(actual):
            raise CheckFailed(f"The outside_weight of {client} is NaN; a family with nothing outside its base currency has 0.0.")
        expect.close(float(actual), -negative, tol=1e-12, what=f"the outside_weight of {client}")
    names = {row["client_id"]: row["name"] for row in read_rows("clients.csv")}
    expect.equal(list(table["name"]), [names[c] for _, c in expected], what=f"the names in {what}")


@check(
    "None of the functions changes the tables it is given",
    category="quality",
    concept="ds.pandas_dataframe",
    feedback="Build new tables. Adding a column to an argument, such as `book[\"outside\"] = ...`, changes "
    "the caller's DataFrame: work on `book.copy()` or on the result of a merge, which is already new.",
)
def inputs_unchanged(s):
    holdings, securities, accounts, clients, fx_rates = tables()
    given = [holdings, securities, accounts, clients, fx_rates]
    copies = [frame.copy() for frame in given]
    book = book_frame()
    book_copy = book.copy()
    try:
        s.fn("rates_as_at")(fx_rates, AS_AT)
        s.fn("family_book")(holdings, securities, accounts, clients, reference_rates())
        s.fn("currency_exposure")(book)
        s.fn("outside_base")(book, clients)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"One of the functions raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for name, before, after in zip(["holdings", "securities", "accounts", "clients", "fx_rates", "book"], copies + [book_copy], given + [book]):
        try:
            pd.testing.assert_frame_equal(after, before, check_exact=False)
        except AssertionError:
            raise CheckFailed(f"The `{name}` DataFrame was changed by the function it was given to.") from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_merge",
    feedback="A hidden set of tables has a family whose base currency is the dollar and holdings in three "
    "currencies, rates from another date, and an account register that lists one account twice. Every "
    "holding is converted with both its own rate and its family's, US dollars at 1.0; and a register with "
    "a repeated key must make the join raise rather than count those holdings twice.",
)
def other_tables(s):
    holdings = pd.DataFrame(
        {
            "account_id": ["A1", "A2", "A3", "A3"],
            "ticker": ["GBX", "USX", "ZAX", "ZAY"],
            "quantity": [1, 1, 1, 1],
            "average_cost": [1.0, 1.0, 1.0, 1.0],
            "market_value": [1000.0, 2000.0, 50000.0, 25000.0],
        }
    )
    securities = pd.DataFrame(
        {
            "ticker": ["GBX", "USX", "ZAX", "ZAY"],
            "name": ["g", "u", "z", "y"],
            "sector": ["Energy", "Energy", "Utilities", "Energy"],
            "currency": ["GBP", "USD", "ZAR", "ZAR"],
            "listed": ["2001-01-01"] * 4,
            "beta": [1.0] * 4,
        }
    )
    accounts = pd.DataFrame(
        {"account_id": ["A1", "A2", "A3"], "client_id": ["C900", "C900", "C900"], "account_type": ["trust"] * 3, "currency": ["GBP", "USD", "ZAR"], "opened": ["2026-01-05"] * 3}
    )
    clients = pd.DataFrame(
        {"client_id": ["C900"], "name": ["Test Family"], "segment": ["HNW"], "base_currency": ["USD"], "risk_profile": ["balanced"], "onboarded": ["2026-01-05"], "adviser": ["Priya Nair"]}
    )
    fx_rates = pd.DataFrame(
        {"date": ["2026-09-30"] * 3 + ["2026-10-01"] * 3, "currency": ["EUR", "GBP", "ZAR"] * 2, "usd_per_unit": [1.10, 1.30, 0.055, 1.11, 1.31, 0.056]}
    )
    rates = call(s, "rates_as_at", fx_rates, "2026-10-01")
    expect.true(isinstance(rates, dict) and abs(float(rates.get("GBP", 0)) - 1.31) < 1e-12 and float(rates.get("USD", 0)) == 1.0, "rates")
    book = frame_result(call(s, "family_book", holdings, securities, accounts, clients, {"GBP": 1.31, "ZAR": 0.056, "EUR": 1.11, "USD": 1.0}), "family_book(...)", BOOK_COLUMNS)
    expect.seq_close(list(book["value_base"]), [1310.0, 2000.0, 2800.0, 1400.0], tol=1e-9, what="the values in dollars")
    table = frame_result(call(s, "outside_base", book, clients), "outside_base(...)", OUTSIDE_COLUMNS)
    expect.close(float(table["outside_weight"].iloc[0]), 5510.0 / 7510.0, tol=1e-12, what="the share outside dollars")
    exposure = frame_result(call(s, "currency_exposure", book), "currency_exposure(...)", EXPOSURE_COLUMNS)
    expect.equal(list(exposure["currency"]), ["ZAR", "USD", "GBP"], what="the currencies, largest first")

    doubled = pd.concat([accounts, accounts.iloc[[2]]], ignore_index=True)
    try:
        result = s.fn("family_book")(holdings, securities, doubled, clients, {"GBP": 1.31, "ZAR": 0.056, "EUR": 1.11, "USD": 1.0})
    except ValueError:
        return
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"raised {type(exc).__name__}", raised=type(exc).__name__) from None
    raise CheckFailed(f"family_book returned {len(result) if isinstance(result, pd.DataFrame) else '?'} rows from a register with a repeated account")
