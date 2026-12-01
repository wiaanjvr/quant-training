import pandas as pd

from qcheck import check, expect


@check("an interpolated treatment was added")
def e1(s):
    treatments = s.var("treatments")
    expect.true(
        isinstance(treatments, dict) and "interpolate" in treatments and "interpolate" in s.stdout,
        "add an \"interpolate\" entry to `treatments` and run",
    )


@check("the stale run was found")
def e2(s):
    repeats = s.var("repeats")
    expect.true(
        isinstance(repeats, pd.DataFrame) and "HVU" in repeats.columns and int(repeats["HVU"].sum()) == 5,
        "create `repeats = table.eq(table.shift())`",
    )


@check("a data contract failed")
def e3(s):
    error = s.error or {}
    expect.true(error.get("type") == "AssertionError", "add the `assert` line at the end and run")


@check("coercion turned text into gaps")
def e4(s):
    coerced = s.var("coerced")
    expect.true(
        isinstance(coerced, pd.Series) and int(coerced.isna().sum()) == 2,
        "create `coerced` with `pd.to_numeric(..., errors=\"coerce\")`",
    )
