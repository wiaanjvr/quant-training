import numpy as np
import pandas as pd

from qcheck import check, expect

T = pd.read_csv("founder_variations.csv", parse_dates=["date"]).set_index("date")


@check("The first 24 months' winner")
def e1(s):
    sr = T.iloc[:24].mean() / T.iloc[:24].std(ddof=1) * np.sqrt(12)
    expect.equal(s.var("best_24_name"), sr.idxmax(), what="best_24_name")
    expect.close(s.var("best_24_sharpe"), sr.max(), rel=1e-6, what="best_24_sharpe")


@check("The best by luck over 30 trials")
def e2(s):
    got = s.var("luck_mean")
    expect.close(got, 0.90, tol=0.06, what="luck_mean")


@check("The walk-forward Sharpe")
def e3(s):
    rows = []
    for start in range(0, len(T) - 24 - 6 + 1, 6):
        score = T.iloc[start:start + 24].mean() / T.iloc[start:start + 24].std(ddof=1)
        k = int(np.nanargmax(score.where(np.isfinite(score)).to_numpy()))
        rows.extend(T.iloc[start + 24:start + 30, k].to_numpy())
    x = np.asarray(rows)
    expect.close(s.var("walk_sharpe"), x.mean() / x.std(ddof=1) * np.sqrt(12),
                 rel=1e-6, what="walk_sharpe")


@check("The final 12-month holdout")
def e4(s):
    development = T.iloc[:53]
    sr = development.mean() / development.std(ddof=1)
    chosen = sr.idxmax()
    holdout = T[chosen].iloc[53:]
    expect.close(s.var("holdout_sharpe"), holdout.mean() / holdout.std(ddof=1) * np.sqrt(12),
                 rel=1e-6, what="holdout_sharpe")
