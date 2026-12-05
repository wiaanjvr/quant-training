import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("founder_panel.parquet")
FIELDS = {"raw_spread": "number", "raw_spread_t": "number", "score_spread": "number", "score_spread_t": "number",
          "score_spread_vw": "number", "raw_top_tech_share": "number", "score_top_tech_share": "number",
          "score_top_small_share": "number", "monotonic": "bool", "explanation": "text"}


def score(panel):
    """Section 3 of the definitions, with numpy percentiles, sector by sector."""
    fam = panel[panel["founder_stake"] > 0].copy()
    fam["score"] = np.nan
    for _, day in fam.groupby("date"):
        lo, hi = np.percentile(day["founder_stake"], [1, 99])
        w = day["founder_stake"].clip(lo, hi)
        for _, idx in day.groupby("sector").groups.items():
            if len(idx) >= 5:
                x = w.loc[idx]
                fam.loc[idx, "score"] = (x - x.mean()) / x.std(ddof=1)
    return fam


def reference(frame, column, n=5, weights=None):
    """A loop over dates: qcut of the first-come ranks, then each group's (weighted) mean."""
    d = frame[frame[column].notna() & frame["next_return"].notna()]
    rows = {}
    for date, day in d.groupby("date", sort=True):
        group = pd.qcut(day[column].rank(method="first"), n, labels=False).to_numpy() + 1
        r = day["next_return"].to_numpy(float)
        w = np.ones(len(day)) if weights is None else day[weights].to_numpy(float)
        row = {k: float(np.sum(w[group == k] * r[group == k]) / np.sum(w[group == k])) for k in range(1, n + 1)}
        row["spread"] = row[n] - row[1]
        rows[day["return_date"].iloc[0]] = row
    return pd.DataFrame(rows).T.sort_index()


FAM = score(PANEL)
FAM["small"] = FAM["mcap"] <= FAM["date"].map(PANEL.groupby("date")["mcap"].median())
RAW, SCORE, VW = reference(FAM, "founder_stake"), reference(FAM, "score"), reference(FAM, "score", weights="mcap")


def mean_t(x):
    return 12 * x.mean(), x.mean() / x.std(ddof=1) * np.sqrt(len(x))


def top(column):
    d = FAM[FAM[column].notna() & FAM["next_return"].notna()].copy()
    d["g"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    return d[d["g"] == 5]


def agree(s, frame, column, label, n=5, weights=None):
    got = s.call("quantile_returns", frame, column, n=n, weights=weights)
    expect.true(isinstance(got, pd.DataFrame), f"`quantile_returns({label})` should return a DataFrame, but it returned {short(got)}.")
    ref = reference(frame, column, n, weights)
    wanted = list(range(1, n + 1)) + ["spread"]
    missing = [c for c in wanted if c not in got.columns]
    expect.true(not missing, f"`quantile_returns({label})` should have the columns {wanted}; it is missing {missing}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`quantile_returns({label})` should be indexed by return_date, in date order: one row per month earned.")
    for c in wanted:
        a, b = got[c].to_numpy(float), ref[c].to_numpy(float)
        if not np.allclose(a, b, rtol=1e-9, atol=1e-12):
            i = int(np.argmax(~np.isclose(a, b, rtol=1e-9, atol=1e-12)))
            expect.true(False, f"`quantile_returns({label})[{c!r}]` for {pd.Timestamp(ref.index[i]).date()} is {a[i]:.6f}; "
                        f"the sort gives {b[i]:.6f}.")


@check("quantile_returns: the score's quintiles", concept="qr.quantile_portfolios",
       feedback="On each date: rank the signal with method=\"first\", qcut the ranks into n groups, average next_return "
       "within each group, and index the result by the month earned (return_date). Spread = group n minus group 1.")
def score_quintiles(s):
    agree(s, FAM, "score", "family, \"score\"")


@check("quantile_returns: weighted by market cap", concept="port.long_short_factors",
       feedback="With weights, each group's return is the sum of weight times return over the sum of weights.")
def weighted(s):
    agree(s, FAM, "score", "family, \"score\", weights=\"mcap\"", weights="mcap")


@check("FINDINGS: the raw stake and the score", concept="qr.cross_sectional_standardisation",
       feedback="Quintile spreads on family companies, equal-weighted: the mean monthly spread times 12, and t on the "
       "monthly spreads with ddof=1; value weights by mcap for the third figure.")
def spreads(s):
    f = s.findings(FIELDS)
    for key, ref in (("raw_spread", mean_t(RAW["spread"])), ("score_spread", mean_t(SCORE["spread"]))):
        expect.close(f[key], ref[0], rel=5e-3, what=f'FINDINGS["{key}"]')
        expect.close(f[f"{key}_t"], ref[1], rel=5e-3, what=f'FINDINGS["{key}_t"]')
    expect.close(f["score_spread_vw"], mean_t(VW["spread"])[0], rel=5e-3, what='FINDINGS["score_spread_vw"]')


@check("FINDINGS: who is in the top quintile", concept="port.size_value",
       feedback="Label quintiles as quantile_returns does; average a True/False column over the top quintile's company-"
       "months. Small means mcap at or below the median of every company in the panel on that date.")
def composition(s):
    f = s.findings(FIELDS)
    expect.close(f["raw_top_tech_share"], (top("founder_stake")["sector"] == "Technology").mean(), tol=2e-3, what='FINDINGS["raw_top_tech_share"]')
    expect.close(f["score_top_tech_share"], (top("score")["sector"] == "Technology").mean(), tol=2e-3, what='FINDINGS["score_top_tech_share"]')
    expect.close(f["score_top_small_share"], top("score")["small"].mean(), tol=2e-3, what='FINDINGS["score_top_small_share"]')


@check("FINDINGS: are the quintiles in order?", concept="qr.quantile_portfolios",
       feedback="Average each quintile's monthly returns and ask whether each is above the one before.")
def monotonic(s):
    f = s.findings(FIELDS)
    legs = SCORE[[1, 2, 3, 4, 5]].mean()
    expect.true(bool(f["monotonic"]) == bool((legs.diff().dropna() > 0).all()),
                f'`FINDINGS["monotonic"]`: the score\'s quintiles average {", ".join(f"{12 * v:.3f}" for v in legs)} a year.')


@check("report.md: findings and limitations, with the figures", concept="qr.signal_construction",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the raw spread, the score's spread and its top-quintile small share from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the raw spread": mean_t(RAW["spread"])[0], "the score's spread": mean_t(SCORE["spread"])[0],
                               "the small share": top("score")["small"].mean()}, rel=5e-3)


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_groupby",
       feedback="Label and group a copy; never add a group column to the caller's frame.")
def no_mutation(s):
    s.expect_no_mutation("quantile_returns", FAM.head(5000).copy(), "score")


def simulated(seed):
    """Twelve months, 60 companies, a signal with no ties, missing values, weights; rows shuffled, own index."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-31", periods=13, freq="ME")
    rows = []
    for k in range(12):
        sig = rng.normal(size=60)
        ret = 0.01 * sig + rng.normal(0, 0.05, 60)
        rows.append(pd.DataFrame({"date": dates[k], "return_date": dates[k + 1], "signal": sig, "next_return": ret,
                                  "size": rng.lognormal(6, 1, 60)}))
    frame = pd.concat(rows, ignore_index=True)
    frame.loc[rng.choice(len(frame), 25, replace=False), "signal"] = np.nan
    frame.loc[rng.choice(len(frame), 25, replace=False), "next_return"] = np.nan
    frame = frame.sample(frac=1.0, random_state=seed)
    frame.index = rng.permutation(len(frame)) + 10_000
    return frame


@check("Hidden check", hidden=True, category="correctness", concept="qr.quantile_portfolios",
       feedback="A hidden check sorts a simulated signal into terciles and deciles, with weights, missing values and "
       "shuffled rows: `n` and `weights` are arguments, and rows without a signal or a return are left out.")
def other_groups(s):
    frame = simulated(20261213)
    agree(s, frame, "signal", "a simulated frame, \"signal\", n=3", n=3)
    agree(s, frame, "signal", "a simulated frame, \"signal\", n=10, weights=\"size\"", n=10, weights="size")


@check("Hidden check", hidden=True, category="edge", concept="qr.quantile_portfolios",
       feedback="A hidden check passes a simulated signal with its months in reverse order and its rows shuffled: the groups "
       "depend on each date's ranking only, and the result is in date order.")
def shuffled(s):
    frame = simulated(20261214).sort_values("date", ascending=False)
    agree(s, frame, "signal", "a simulated frame in reverse date order, \"signal\"")


@check("Hidden check", hidden=True, category="edge", concept="qr.quantile_portfolios",
       feedback="A hidden check passes a signal that takes only a few values, so most companies tie: ranking first (ties "
       "broken in row order) gives every group its share; cutting the values themselves cannot.")
def ties(s):
    rng = np.random.default_rng(20261222)
    frame = simulated(20261223)
    frame["signal"] = np.where(frame["signal"].notna(), rng.integers(1, 4, len(frame)).astype(float), np.nan)
    agree(s, frame, "signal", "a simulated frame whose signal takes three values, \"signal\", n=4", n=4)
