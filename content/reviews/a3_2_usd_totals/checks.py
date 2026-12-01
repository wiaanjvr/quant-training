import numpy as np

from qcheck import CheckFailed, check, expect

RATES = np.array([1.067683, 1.230671, 0.057047, 1.0])  # EUR, GBP, ZAR, USD at the October month end


def totals(s, values, rates, what):
    try:
        result = s.call("usd_totals", values, rates)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise
    if isinstance(result, (np.generic, float, int)):
        raise CheckFailed(
            f"`{what}` gave the single number {float(result):,.2f}: every account added together. `.sum()` "
            "without an `axis` collapses everything; one total per account needs the sum across the currencies."
        )
    expect.true(isinstance(result, np.ndarray), f"`{what}` should return a NumPy array, not a {type(result).__name__}.")
    accounts = values.shape[0]
    expect.true(
        result.shape == (accounts,),
        f"`{what}` has shape {result.shape}; with {accounts} account{'s' if accounts != 1 else ''} it should be "
        f"({accounts},), one total per account.",
    )
    return result


def reference(values, rates):
    return [sum(float(values[i, j]) * float(rates[j]) for j in range(values.shape[1])) for i in range(values.shape[0])]


def expect_totals(result, expected, what):
    for i, (got, want) in enumerate(zip(result.tolist(), expected)):
        if abs(got - want) > 1e-6:
            raise CheckFailed(f"`{what}[{i}]` should be {want:,.2f} USD, but it is {got:,.2f}.")


@check(
    "Each account's amounts converted at their own rates and added up",
    concept="ds.numpy_broadcasting",
    feedback="`values * usd_per_unit` lines the `(k,)` rates up with the `k` columns, so every amount is "
    "converted at its own currency's rate. `.sum(axis=1)` then adds across the currencies, leaving one "
    "total per account.",
)
def three_accounts(s):
    values = np.array(
        [[250_000.0, 0.0, 1_200_000.0, 40_000.0], [0.0, 810_000.0, 0.0, 15_500.0], [95_000.0, 60_000.0, 0.0, 0.0]]
    )
    result = totals(s, values, RATES, "usd_totals(values, usd_per_unit)")
    expect_totals(result, reference(values, RATES), "usd_totals(values, usd_per_unit)")


@check(
    "Four accounts and four currencies: the rates still go with the columns",
    category="edge",
    concept="ds.numpy_broadcasting",
    feedback="With as many accounts as currencies, rates reshaped into a column, `usd_per_unit[:, None]`, "
    "are applied one per account and the arithmetic runs without an error. The rates belong to the "
    "currencies, which are the columns: multiply by the `(k,)` array as it is.",
)
def square(s):
    values = np.array(
        [
            [100_000.0, 0.0, 0.0, 0.0],
            [0.0, 100_000.0, 0.0, 0.0],
            [0.0, 0.0, 100_000.0, 0.0],
            [10_000.0, 10_000.0, 10_000.0, 10_000.0],
        ]
    )
    result = totals(s, values, RATES, "usd_totals(values, usd_per_unit)")
    expect_totals(result, reference(values, RATES), "usd_totals(values, usd_per_unit)")


@check(
    "A single account gives a single total",
    category="edge",
    concept="ds.numpy_broadcasting",
)
def one_account(s):
    values = np.array([[0.0, 0.0, 2_500_000.0, 0.0]])
    result = totals(s, values, RATES, "usd_totals(values, usd_per_unit)")
    expect_totals(result, [142_617.5], "usd_totals(values, usd_per_unit)")
