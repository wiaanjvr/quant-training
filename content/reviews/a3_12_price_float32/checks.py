import numpy as np
import pandas as pd

from qcheck import check, expect


@check(
    "The closing prices are safe in 32 bits at two decimals",
    concept="ds.memory_dtypes",
    feedback="Convert to float32, back to float64, round to `decimals` places, and compare with the original. "
    "Every closing price has at most six significant digits, so it should survive.",
)
def prices(s):
    close = pd.read_parquet("prices.parquet")["close"]
    s.expect_call("float32_is_safe", close, 2, returns=True)


@check(
    "The ledger's cash amounts are not",
    concept="ds.memory_dtypes",
    feedback="An amount in the tens of millions with two decimals needs ten significant digits; float32 keeps "
    "about seven. Compare after rounding back, not before converting.",
)
def amounts(s):
    amount = pd.read_parquet("transactions.parquet")["amount"]
    s.expect_call("float32_is_safe", amount, 2, returns=False)


@check(
    "Small cases: one decimal is easy, 2 to the power 24 plus one is not",
    category="edge",
    concept="ds.memory_dtypes",
    feedback="16,777,217 is the first whole number float32 cannot store: it becomes 16,777,216.",
)
def small(s):
    s.expect_call("float32_is_safe", np.array([0.1, 0.2, 1234.5]), 1, returns=True)
    s.expect_call("float32_is_safe", np.array([16_777_216.0, 16_777_217.0]), 0, returns=False)


@check(
    "Missing values are ignored, and the answer is a bool",
    category="edge",
    concept="ds.memory_dtypes",
    feedback="NaN never equals NaN, so a comparison that keeps missing values reports a safe column as unsafe. "
    "Drop them first, and return `bool(...)` rather than a NumPy boolean.",
)
def missing(s):
    result = s.call("float32_is_safe", pd.Series([12.5, np.nan, 7.25]), 2)
    expect.true(result is True, f"`float32_is_safe(pd.Series([12.5, nan, 7.25]), 2)` should be True (a bool); it is {result!r}.")
