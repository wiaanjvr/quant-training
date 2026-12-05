import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
FIELDS = {"ic_vendor": "number", "ic_vendor_t": "number", "ic_trap": "number", "ic_trap_t": "number", "ic_survivors": "number", "ic_survivors_t": "number",
          "ic_look_ahead": "number", "ic_look_ahead_t": "number", "ic_clean": "number", "ic_clean_t": "number",
          "survivorship_effect": "number", "look_ahead_effect": "number", "missing_companies": "number",
          "clears_plan_hurdle": "bool", "explanation": "text"}


def joined(on):
    parts = []
    for d in sorted(PANEL["date"].unique()):
        known = FOUNDERS[FOUNDERS[on] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        parts.append(known.assign(date=d)[["date", "company_id", "founder_stake"]])
    return PANEL.merge(pd.concat(parts), on=["date", "company_id"], how="left")


def ref_ic(frame):
    """Pearson correlation of average ranks within each date (Spearman, by hand)."""
    f = frame[(frame["founder_stake"] > 0) & frame["next_return"].notna()]
    out = {}
    for d, g in f.groupby("date"):
        if len(g) >= 2:
            out[d] = np.corrcoef(g["founder_stake"].rank().to_numpy(), g["next_return"].rank().to_numpy())[0, 1]
    return pd.Series(out, dtype=float).sort_index()


def mean_t(ic):
    return ic.mean(), ic.mean() / ic.std(ddof=1) * np.sqrt(len(ic))


def vendor():
    """The vendor's month ends by a loop over tickers; the next close by position; the founder row by a filter."""
    vp = pd.read_csv("vendor_prices.csv", parse_dates=["date"])
    ends = set(vp.groupby(vp["date"].dt.to_period("M"))["date"].max())
    vp = vp[vp["date"].isin(ends)]
    parts = []
    for ticker, g in vp.groupby("ticker"):
        g = g.sort_values("date")
        close = g["close"].to_numpy(float)
        nxt = np.append(close[1:] / close[:-1] - 1, np.nan)
        parts.append(pd.DataFrame({"date": g["date"].to_numpy(), "ticker": ticker, "next_return": nxt}))
    v = pd.concat(parts)
    v = v[(v["date"] >= "2021-05-31") & (v["date"] <= "2026-09-30")]
    states = []
    for d in sorted(v["date"].unique()):
        known = FOUNDERS[FOUNDERS["effective_on"] <= d].sort_values(["effective_on", "published_on"]).groupby("ticker").tail(1)
        states.append(known.assign(date=d)[["date", "ticker", "founder_stake"]])
    return v.merge(pd.concat(states), on=["date", "ticker"], how="left")


EFF, PUB = joined("effective_on"), joined("published_on")
CELLS = {"vendor": mean_t(ref_ic(vendor())), "trap": mean_t(ref_ic(EFF[EFF["survivor"]])), "survivors": mean_t(ref_ic(PUB[PUB["survivor"]])),
         "look_ahead": mean_t(ref_ic(EFF)), "clean": mean_t(ref_ic(PUB))}


def series(s, frame, label):
    got = s.call("stake_ic", frame)
    expect.true(isinstance(got, pd.Series), f"`stake_ic({label})` should return a Series, but it returned {short(got)}.")
    return got


def agree(s, frame, label):
    got, ref = series(s, frame, label), ref_ic(frame)
    expect.equal(len(got), len(ref), what=f"len(stake_ic({label}))")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index),
                f"`stake_ic({label})` should be indexed by date, in date order, one per date with at least two family companies.")
    for day in ref.index:
        expect.close(got.loc[day], ref.loc[day], kind="numerical", what=f"stake_ic({label})[{day.date()}]")


@check("stake_ic: the monthly ICs point in time", concept="qr.point_in_time_universe",
       feedback="On each date, the Spearman correlation between the family stake and next month's return, among rows with "
       "a stake above zero and a return.")
def ic_clean_series(s):
    agree(s, PUB, "the point-in-time panel")


@check("FINDINGS: Tobias's test, exactly as he ran it", concept="sql.lag_lead",
       feedback="On the vendor's file: keep each calendar month's last date, give each row the next month end's close of "
       "the same ticker over its own minus one, keep May 2021 to September 2026, join the founder rows by ticker as of "
       "effective_on, then the plan's statistic.")
def vendor_ic(s):
    f = s.findings(FIELDS)
    expect.close(f["ic_vendor"], CELLS["vendor"][0], kind="numerical", what='FINDINGS["ic_vendor"]')
    expect.close(f["ic_vendor_t"], CELLS["vendor"][1], kind="numerical", what='FINDINGS["ic_vendor_t"]')


@check("FINDINGS: Tobias's test on the panel, and the clean test", concept="qr.look_ahead_bias",
       feedback="The same statistic on the survivors with year-end dating, and on every company point in time; t is the "
       "mean over its standard error with ddof=1.")
def ends(s):
    f = s.findings(FIELDS)
    for key in ("trap", "clean"):
        expect.close(f[f"ic_{key}"], CELLS[key][0], kind="numerical", what=f'FINDINGS["ic_{key}"]')
        expect.close(f[f"ic_{key}_t"], CELLS[key][1], kind="numerical", what=f'FINDINGS["ic_{key}_t"]')


@check("FINDINGS: one trap at a time", concept="qr.survivorship_bias",
       feedback="Survivors point in time isolates survivorship; every company with year-end dating isolates look-ahead. "
       "Each effect is that cell's IC minus the clean IC.")
def middles(s):
    f = s.findings(FIELDS)
    for key in ("survivors", "look_ahead"):
        expect.close(f[f"ic_{key}"], CELLS[key][0], kind="numerical", what=f'FINDINGS["ic_{key}"]')
        expect.close(f[f"ic_{key}_t"], CELLS[key][1], kind="numerical", what=f'FINDINGS["ic_{key}_t"]')
    expect.close(f["survivorship_effect"], CELLS["survivors"][0] - CELLS["clean"][0], kind="numerical", what='FINDINGS["survivorship_effect"]')
    expect.close(f["look_ahead_effect"], CELLS["look_ahead"][0] - CELLS["clean"][0], kind="numerical", what='FINDINGS["look_ahead_effect"]')


@check("FINDINGS: what the vendor's file leaves out, and the plan's verdict", concept="qr.point_in_time_universe",
       feedback="Count the panel's companies that did not survive, once each. The clean t is compared with the hurdle "
       "the plan set before the data, 2.64.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.equal(f["missing_companies"], int(PANEL.loc[~PANEL["survivor"], "company_id"].nunique()), what='FINDINGS["missing_companies"]')
    expect.true(bool(f["clears_plan_hurdle"]) == bool(CELLS["clean"][1] > 2.64),
                f'`FINDINGS["clears_plan_hurdle"]`: the clean t is {CELLS["clean"][1]:.2f} against a hurdle of 2.64.')


@check("report.md: findings and limitations, with the figures", concept="qr.look_ahead_bias",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the vendor-file IC, the clean IC and the clean t from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the vendor-file IC": CELLS["vendor"][0], "the clean IC": CELLS["clean"][0], "the clean t": CELLS["clean"][1]})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_merge",
       feedback="Filter and group copies; never add columns to the caller's frame.")
def no_mutation(s):
    s.expect_no_mutation("stake_ic", PUB.head(4000).copy())


def odd_frame():
    """Unsorted dates, ties in stakes, zero and NaN stakes, NaN returns, a date with a single family company."""
    rng = np.random.default_rng(20261208)
    dates = pd.to_datetime(["2023-03-31", "2023-01-31", "2023-02-28"])
    rows = []
    for d in dates:
        n = 40
        stake = np.round(rng.uniform(0, 0.4, n), 2)
        stake[:6] = 0.0
        stake[6:8] = np.nan
        ret = rng.normal(0.01, 0.08, n)
        ret[8:10] = np.nan
        rows.append(pd.DataFrame({"date": d, "founder_stake": stake, "next_return": ret, "sector": "X"}))
    lonely = pd.DataFrame({"date": pd.to_datetime(["2023-04-28", "2023-04-28"]), "founder_stake": [0.2, 0.0],
                           "next_return": [0.05, 0.01], "sector": "X"})
    frame = pd.concat(rows + [lonely]).sample(frac=1.0, random_state=7)
    frame.index = range(1000, 1000 + len(frame))
    return frame


@check("Hidden check", hidden=True, category="edge", concept="stat.population_sample",
       feedback="A hidden check passes a small frame with shuffled dates, tied stakes, zero and missing stakes, missing "
       "returns and a date with only one family company: only family companies with a return count, ties take average "
       "ranks, and a date needs at least two companies.")
def odd(s):
    agree(s, odd_frame(), "a small shuffled frame")


@check("Hidden check", hidden=True, category="correctness", concept="qr.survivorship_bias",
       feedback="A hidden check runs stake_ic on the survivors with year-end dating: the ICs must be the same statistic, "
       "computed only on the rows given.")
def trap_series(s):
    agree(s, EFF[EFF["survivor"]], "the survivors with year-end dating")
