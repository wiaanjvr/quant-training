import numpy as np
import pandas as pd

from engine import backtest


def reversal_scores(panel, returns):
    """Minus each company's return over the month ending on each date, in long format."""
    last = returns.stack().rename("last").rename_axis(["date", "company_id"]).reset_index()
    d = panel[["date", "company_id"]].merge(last, on=["date", "company_id"], how="inner")
    d = d.sort_values(["date", "company_id"]).reset_index(drop=True)
    return pd.DataFrame({"date": d["date"], "company_id": d["company_id"], "reversal": -d["last"]})


def quintiles(frame, column):
    """Quintile of `column` on each date (1 lowest, 5 highest), rows in (date, company_id) order."""
    d = frame[frame[column].notna()].sort_values(["date", "company_id"])
    q = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    return d.assign(q=q)


def spread(frame, column):
    legs = quintiles(frame, column).groupby(["return_date", "q"])["next_return"].mean().unstack()
    return legs[5] - legs[1]


def annual_and_t(x):
    return 12 * x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


panel = pd.read_parquet("research_panel.parquet")
returns = panel.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
signals = panel.drop(columns=["next_return", "return_date"])
rev = reversal_scores(signals, returns).merge(panel[["date", "company_id", "next_return", "return_date"]], on=["date", "company_id"])

mom_spread, mom_t = annual_and_t(spread(panel, "mom"))
rev_spread, rev_t = annual_and_t(spread(rev, "reversal"))

q = quintiles(rev, "reversal")
legs = q[q["q"].isin([1, 5])]
sign = np.where(legs["q"] == 5, 1.0, -1.0)
weight = sign / legs.groupby(["date", "q"])["company_id"].transform("count")
weights = legs.assign(weight=weight).pivot(index="date", columns="company_id", values="weight").fillna(0.0)
run = backtest(weights, returns, periods_per_year=12)
months = returns.index[returns.index > weights.index[0]]
rev_turnover = run["turnover"].loc[months].mean()

cheap = panel.loc[panel["bm"] > 0, ["date", "company_id", "bm"]].copy()
position = {d: k for k, d in enumerate(sorted(panel["date"].unique()))}
cheap["k"] = cheap["date"].map(position)
cheap["dev"] = np.log(cheap["bm"]) - np.log(cheap["bm"]).groupby(cheap["company_id"]).transform("mean")
cheap = cheap.sort_values(["company_id", "k"])
cheap["prev"] = cheap.groupby("company_id")["dev"].shift(1)
pairs = cheap[cheap.groupby("company_id")["k"].diff() == 1]
X = np.column_stack([np.ones(len(pairs)), pairs["prev"]])
phi = np.linalg.lstsq(X, pairs["dev"].to_numpy(), rcond=None)[0][1]

FINDINGS = {
    "mom_spread": mom_spread, "mom_t": mom_t, "rev_spread": rev_spread, "rev_t": rev_t,
    "rev_turnover": rev_turnover, "rev_break_even_bps": rev_spread / (12 * rev_turnover) * 1e4,
    "cheapness_phi": phi, "cheapness_half_life": np.log(0.5) / np.log(phi),
    "momentum_works_here": bool(mom_spread > 0 and mom_t > 1.96),
    "explanation": "In the screening universe, which was built so that prices revert towards fundamentals, 12-1 momentum "
                   "lost heavily and last month's losers beat its winners; a property of this simulated market, not "
                   "evidence about real ones.",
}
for key, value in FINDINGS.items():
    print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
