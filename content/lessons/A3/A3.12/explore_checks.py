import pandas as pd

from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    try:
        return float(value)
    except (TypeError, ValueError):
        expect.true(False, f"`{name}` should be a number")


@check("the pandas frame was compacted with categoricals")
def e1(s):
    compact = s.var("compact")
    expect.true(isinstance(compact, pd.DataFrame), "`compact` should be a pandas DataFrame")
    categorical = [c for c in compact.columns if isinstance(compact[c].dtype, pd.CategoricalDtype)]
    expect.true(len(categorical) >= 3, "convert the repeated text columns with `astype(... \"category\" ...)`")
    original = s.var("pandas_tx").memory_usage(deep=True).sum()
    expect.true(compact.memory_usage(deep=True).sum() < 0.6 * original, "`compact` should be much smaller than `pandas_tx`")


@check("the Float32 drift on rand amounts was measured")
def e2(s):
    drift = _number(s, "drift")
    expect.true(abs(drift) > 1, "`drift` should be the Float32 sum of the ZAR amounts minus the Float64 sum")


@check("a lazy plan was explained")
def e3(s):
    expect.true(s.uses_call("scan_parquet") and s.uses_call("explain"), "build the plan with `pl.scan_parquet` and print `plan.explain()`")
    expect.true("PROJECT" in s.stdout and "SELECTION" in s.stdout, "print the result of `plan.explain()`")


@check("medians from warmed-up, repeated timings")
def e4(s):
    expect.true(s.uses_call("median"), "use `statistics.median` on the repeated timings")
    _number(s, "pandas_ms")
    _number(s, "polars_ms")
