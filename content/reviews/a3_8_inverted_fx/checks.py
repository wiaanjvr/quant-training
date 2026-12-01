import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short


def month_end():
    holdings = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv")[["account_id", "currency"]], on="account_id")
    rates = pd.read_csv("fx_rates.csv")
    fx = rates[rates["date"] == "2026-10-30"].set_index("currency")["usd_per_unit"]
    fx["USD"] = 1.0
    return holdings, fx


def converted(s, holdings, fx, what):
    result = s.call("usd_values", holdings, fx)
    expect.true(isinstance(result, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    expect.true("usd_value" in result.columns, f"`{what}` should have a `usd_value` column.")
    expect.true(len(result) == len(holdings), f"`{what}` should have one row per holding: {len(holdings)}, not {len(result)}.")
    return result


@check(
    "One holding at a time: 1,000 rand, 1,000 euro and 1,000 dollars",
    concept="se.debugging",
    feedback="A rate in US dollars per unit converts by multiplying: 1,000 rand x 0.057 = 57 dollars. Dividing "
    "gives 17,544 dollars, and only a rate of exactly 1, the dollar's own, hides the difference.",
)
def minimal_case(s):
    fx = pd.Series({"USD": 1.0, "EUR": 1.0677, "ZAR": 0.057})
    holdings = pd.DataFrame({"account_id": ["A", "B", "C"], "currency": ["ZAR", "EUR", "USD"], "market_value": [1000.0, 1000.0, 1000.0]})
    result = converted(s, holdings, fx, "usd_values(holdings, fx)")
    for row, expected in zip(range(3), [57.0, 1067.7, 1000.0]):
        expect.close(float(result["usd_value"].iloc[row]), expected, tol=1e-6, what=f"the usd_value of 1,000 {holdings['currency'][row]}")


@check(
    "The month-end book: every account in US dollars",
    concept="se.debugging",
    feedback="Once the conversion is right, the Mokoena rand account is worth about 1.75 million dollars and the "
    "Brandt sterling account about 9.65 million.",
)
def month_end_book(s):
    holdings, fx = month_end()
    result = converted(s, holdings, fx, "usd_values(holdings, fx)")
    expected = holdings["market_value"].to_numpy() * holdings["currency"].map(fx).to_numpy()
    got = result["usd_value"].to_numpy(dtype="float64")
    wrong = np.flatnonzero(~np.isclose(got, expected, rtol=1e-12, atol=1e-6))
    if len(wrong):
        row = holdings.iloc[wrong[0]]
        raise CheckFailed(
            f"The usd_value of {row['ticker']} in {row['account_id']} ({row['market_value']:,.2f} {row['currency']}) "
            f"should be {expected[wrong[0]]:,.2f}, but it is {got[wrong[0]]:,.2f}."
        )


@check(
    "Every column of the holdings is kept, and the holdings table is not changed",
    category="quality",
    concept="se.debugging",
    feedback="Work on `holdings.copy()` and add `usd_value` to the copy; the caller's table keeps its own "
    "columns and values.",
)
def kept_and_untouched(s):
    holdings, fx = month_end()
    before = holdings.copy()
    try:
        result = s.fn("usd_values")(holdings, fx)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`usd_values(holdings, fx)` raised {type(exc).__name__}: {exc}") from None
    expect.true(holdings.equals(before), "`usd_values` changed the holdings table it was given.")
    expect.equal(list(result.columns), list(holdings.columns) + ["usd_value"], what="list(usd_values(holdings, fx).columns)")
