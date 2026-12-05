import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short


def frame(seed=20261227):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2030-01-31", periods=18, freq="ME")
    return pd.DataFrame({
        "fee_slope": rng.normal(0.004, 0.025, 18),
        "alpha_rank": rng.normal(0.006, 0.022, 18),
        "drawdown_rank": rng.normal(0.002, 0.021, 18),
    }, index=dates)


def reference(table, development_rows):
    ordered = table.sort_index()
    if development_rows < 2 or len(ordered) - development_rows < 2:
        raise ValueError
    development, holdout = ordered.iloc[:development_rows], ordered.iloc[development_rows:]
    scores = development.mean() / development.std(ddof=1)
    sd = development.std(ddof=1).to_numpy()
    eligible = [j for j, value in enumerate(scores.to_numpy()) if np.isfinite(value) and sd[j] > 1e-14]
    if not eligible:
        raise ValueError
    position = max(eligible, key=lambda j: (scores.iloc[j], -j))
    tail = holdout.iloc[:, position]
    return {
        "choice": str(ordered.columns[position]),
        "holdout_sharpe": float(tail.mean() / tail.std(ddof=1) * math.sqrt(12)),
    }


def agree(s, table, rows=12, label="manager rules"):
    got = s.call("locked_manager_holdout", table, rows)
    expected = reference(table, rows)
    expect.true(isinstance(got, dict) and set(got) == {"choice", "holdout_sharpe"},
                f"`locked_manager_holdout({label})` should return exactly choice and holdout_sharpe; it returned {short(got)}.")
    expect.equal(got["choice"], expected["choice"], what=f"locked_manager_holdout({label})['choice']")
    expect.close(got["holdout_sharpe"], expected["holdout_sharpe"], kind="numerical",
                 what=f"locked_manager_holdout({label})['holdout_sharpe']")


@check("One manager-reporting rule is selected on development time", concept="qr.out_of_sample_discipline",
       feedback="Choose the largest finite sample Sharpe ratio from only the first development_rows, then score that "
                "column on the untouched remainder.")
def manager(s):
    agree(s, frame())


@check("Rows may arrive backwards without moving the boundary", category="edge",
       concept="qr.out_of_sample_discipline",
       feedback="Sort a copy by date before splitting: a reversed file does not reverse the meaning of development.")
def backwards(s):
    agree(s, frame(20261228).iloc[::-1])


@check("Flat rules are ineligible and ties keep the first column", category="edge",
       concept="qr.out_of_sample_discipline",
       feedback="A zero standard deviation is not a winning Sharpe ratio; equal finite values keep the original column order.")
def ties(s):
    table = frame(20261229)
    table.iloc[:12, 0] = 0.0
    table.iloc[:12, 2] = table.iloc[:12, 1]
    agree(s, table)


@check("An invalid split or an all-flat development set raises", category="edge",
       concept="qr.out_of_sample_discipline",
       feedback="There must be at least two development and holdout rows and one finite development Sharpe ratio.")
def invalid(s):
    expect.raises(ValueError, s.fn("locked_manager_holdout"), frame().iloc[:5], 4)
    table = pd.DataFrame(0.01, index=frame().index, columns=["a", "b"])
    expect.raises(ValueError, s.fn("locked_manager_holdout"), table, 12)


@check("The manager table is not changed", category="quality", concept="qr.out_of_sample_discipline",
       feedback="Sort, split and calculate into new objects.")
def no_mutation(s):
    s.expect_no_mutation("locked_manager_holdout", frame().copy(), 12)
