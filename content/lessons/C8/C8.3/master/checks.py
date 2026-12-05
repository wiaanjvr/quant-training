import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
FOUNDERS = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
INCOME = pd.read_parquet("quarterly_income.parquet")
FIELDS = {"excluded_share": "number", "ic_mean": "number", "ic_nw_t": "number", "spread": "number", "spread_t": "number",
          "plain_ic": "number", "clears_plan_hurdle": "bool", "explanation": "text"}


def founder_rows(panel, founders):
    parts = []
    for d in pd.unique(panel["date"]):
        known = founders[founders["published_on"] <= d].sort_values(["effective_on", "published_on"]).groupby("company_id").tail(1)
        parts.append(known.assign(date=d)[["date", "company_id", "founder_stake"]])
    return panel[["date", "company_id", "sector"]].merge(pd.concat(parts), on=["date", "company_id"], how="left")


def income_rows(panel, income):
    """The frontier of each company's filings (a new latest quarter or a restatement of it), then an as-of join."""
    f = income.sort_values(["company_id", "published_on", "filing_id"])
    front = f[f["period_end"] >= f.groupby("company_id")["period_end"].cummax()]
    grid = panel[["date", "company_id"]].drop_duplicates().sort_values("date")
    out = pd.merge_asof(grid, front.sort_values(["published_on", "filing_id"])[["company_id", "published_on", "net_income_m"]],
                        left_on="date", right_on="published_on", by="company_id")
    return out[["date", "company_id", "net_income_m"]]


def standardise(keep):
    rows = []
    for d, day in keep.groupby("date"):
        lo, hi = np.percentile(day["founder_stake"], [1, 99])
        w = day["founder_stake"].clip(lo, hi)
        for _, idx in day.groupby("sector").groups.items():
            if len(idx) >= 5:
                x = w.loc[idx].to_numpy(float)
                rows += list(zip([d] * len(idx), day.loc[idx, "company_id"], (x - x.mean()) / x.std(ddof=1)))
    return pd.DataFrame(rows, columns=["date", "company_id", "score"]).sort_values(["date", "company_id"]).reset_index(drop=True)


def reference(panel, founders, income):
    base = founder_rows(panel, founders).merge(income_rows(panel, income), on=["date", "company_id"], how="left")
    return standardise(base[(base["founder_stake"] > 0) & (base["net_income_m"] > 0)]), base


def ic_series(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()]
    return pd.Series({k: np.corrcoef(g[column].rank(), g["next_return"].rank())[0, 1] for k, g in d.groupby("date")})


def nw_t(x, lags=3):
    x = np.asarray(x, float)
    n, e = len(x), x - x.mean()
    s = sum((1 if l == 0 else 2 * (1 - l / (lags + 1))) * (e[l:] @ e[: n - l]) / n for l in range(lags + 1))
    return x.mean() / np.sqrt(s / n)


REF, BASE = reference(PANEL, FOUNDERS, INCOME)
FRAME = PANEL.merge(REF, on=["date", "company_id"], how="left")
IC = ic_series(FRAME, "score")
FAMILY = BASE[BASE["founder_stake"] > 0]
PLAIN = PANEL.merge(standardise(FAMILY), on=["date", "company_id"], how="left")
_d = FRAME[FRAME["score"].notna()].copy()
_d["q"] = _d.groupby("date")["score"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
_legs = _d.groupby(["date", "q"])["next_return"].mean().unstack()
SPREAD = _legs[5] - _legs[1]


def agree(s, panel, founders, income, label):
    got = s.call("founder_signal", panel, founders, income)
    expect.true(isinstance(got, pd.DataFrame) and {"date", "company_id", "score"} <= set(got.columns),
                f"`founder_signal({label})` should return a DataFrame with date, company_id and score; it returned {short(got)}.")
    ref = reference(panel, founders, income)[0]
    expect.equal(len(got), len(ref), what=f"len(founder_signal({label}))")
    same_keys = (pd.DatetimeIndex(got["date"]).equals(pd.DatetimeIndex(ref["date"]))
                 and np.array_equal(got["company_id"].to_numpy(), ref["company_id"].to_numpy()))
    expect.true(same_keys, f"`founder_signal({label})` should score exactly the profitable family companies with a large "
                "enough sector, sorted by date and company_id.")
    bad = ~np.isclose(got["score"].to_numpy(float), ref["score"].to_numpy(float), rtol=1e-9, atol=1e-12)
    expect.true(not bad.any(), f"`founder_signal({label})['score']` differs from the definition on {int(bad.sum())} row(s).")


@check("The signal on every date", concept="qr.signal_construction",
       feedback="Point-in-time founder row, stake above zero, latest known quarter in force with net income above zero; "
       "then winsorise per date and z-score per date and sector (ddof=1, at least five) among those companies only.")
def signal(s):
    agree(s, PANEL, FOUNDERS, INCOME, "panel, founders, income")


@check("No look-ahead with three dated inputs", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the panel by date and the founder rows and the filings by published_on. A score that "
       "moves used a founder row or a filing published after its date, or a statistic of later dates.")
def auditor(s):
    s.expect_no_lookahead("founder_signal", PANEL[["date", "company_id", "sector"]].copy(), FOUNDERS, INCOME,
                          date_column="date", cut={0: "published_on", 1: "published_on"})


@check("FINDINGS: who is left out, and the IC", concept="qr.cross_sectional_standardisation",
       feedback="The excluded share is over family company-months (stake above zero, point in time). The IC is the "
       "Spearman correlation per date with next_return; its Newey-West t uses 3 lags, Bartlett weights, no small-sample factor.")
def findings_ic(s):
    f = s.findings(FIELDS)
    expect.close(f["excluded_share"], 1 - (FAMILY["net_income_m"] > 0).mean(), kind="numerical", what='FINDINGS["excluded_share"]')
    expect.close(f["ic_mean"], IC.mean(), kind="numerical", what='FINDINGS["ic_mean"]')
    expect.close(f["ic_nw_t"], nw_t(IC.to_numpy()), kind="numerical", what='FINDINGS["ic_nw_t"]')


@check("FINDINGS: the spread, the plain score and the hurdle", concept="qr.quantile_portfolios",
       feedback="C8.3's quintile sort on your signal (equal weights, times 12, classical t); the plain score over all "
       "family companies; the hurdle the plan set, 2.64.")
def findings_rest(s):
    f = s.findings(FIELDS)
    expect.close(f["spread"], 12 * SPREAD.mean(), rel=5e-3, what='FINDINGS["spread"]')
    expect.close(f["spread_t"], SPREAD.mean() / SPREAD.std(ddof=1) * np.sqrt(len(SPREAD)), rel=5e-3, what='FINDINGS["spread_t"]')
    expect.close(f["plain_ic"], ic_series(PLAIN, "score").mean(), kind="numerical", what='FINDINGS["plain_ic"]')
    expect.true(bool(f["clears_plan_hurdle"]) == bool(nw_t(IC.to_numpy()) > 2.64),
                f'`FINDINGS["clears_plan_hurdle"]`: the Newey-West t is {nw_t(IC.to_numpy()):.2f} against 2.64.')


@check("report.md: findings and limitations, with the figures", concept="qr.signal_construction",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the IC, its t-statistic and the excluded share from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the IC": IC.mean(), "its t-statistic": nw_t(IC.to_numpy()),
                               "the excluded share": 1 - (FAMILY["net_income_m"] > 0).mean()})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_groupby",
       feedback="Filter, sort and merge copies; never sort the caller's tables in place or add columns to them.")
def no_mutation(s):
    part = PANEL[PANEL["date"] >= "2026-06-30"].copy()
    s.expect_no_mutation("founder_signal", part, FOUNDERS.copy(), INCOME.copy())


def hand_built():
    """One date, two sectors of family companies (nine and eight), with: a profit restated into a loss before the date
    (and one on the same day, ordered by filing_id); a restatement after the date; a quarter not yet published; an older
    quarter published late; a restatement with a missing figure; a founder row published after the date."""
    d = pd.to_datetime
    date = d("2024-06-28")
    ids = list(range(1, 18))
    panel = pd.DataFrame({"date": date, "company_id": ids, "sector": ["A"] * 9 + ["B"] * 8}).sample(frac=1.0, random_state=3)
    stakes = [0.10, 0.22, 0.31, 0.17, 0.40, 0.08, 0.27, 0.15, 0.36, 0.12, 0.25, 0.18, 0.33, 0.21, 0.05, 0.29, 0.14]
    founders = pd.DataFrame({"company_id": ids, "effective_on": d("2023-12-31"), "published_on": d("2024-03-01"),
                             "founder_ceo": 1, "founder_stake": stakes})
    founders.loc[len(founders)] = [3, d("2024-06-30"), d("2024-07-15"), 1, 0.70]       # published after the date
    rows = []
    fid = 1
    for c in ids:
        rows.append((fid, c, 2024, 1, d("2024-03-31"), d("2024-05-10"), 5.0 + c)); fid += 1
    rows.append((fid, 2, 2024, 1, d("2024-03-31"), d("2024-06-03"), -1.0)); fid += 1   # restated into a loss before the date
    rows.append((fid, 4, 2024, 1, d("2024-03-31"), d("2024-05-10"), -2.0)); fid += 1   # same day, later filing: a loss
    rows.append((fid, 5, 2024, 1, d("2024-03-31"), d("2024-07-20"), -3.0)); fid += 1   # restated after the date: ignored
    rows.append((fid, 6, 2024, 2, d("2024-06-30"), d("2024-08-09"), -4.0)); fid += 1   # next quarter, not yet published
    rows.append((fid, 10, 2023, 4, d("2023-12-31"), d("2024-06-10"), -5.0)); fid += 1  # older quarter published late: not latest
    rows.append((fid, 11, 2024, 1, d("2024-03-31"), d("2024-06-12"), None)); fid += 1  # restatement with a missing figure
    income = pd.DataFrame(rows, columns=["filing_id", "company_id", "fiscal_year", "fiscal_quarter", "period_end", "published_on", "net_income_m"])
    return panel, founders, income.sample(frac=1.0, random_state=4)


@check("Hidden check", hidden=True, category="edge", concept="qr.look_ahead_bias",
       feedback="A hidden check uses a few hand-built companies: a profit restated into a loss before the date (and one "
       "on the same day, ordered by filing_id), a restatement after the date, a quarter not yet published, an older quarter "
       "published late, a missing figure, and a founder row published after the date. Only what was known that day counts.")
def hand(s):
    panel, founders, income = hand_built()
    agree(s, panel, founders, income, "hand-built inputs")


@check("Hidden check", hidden=True, category="correctness", concept="qr.cross_sectional_standardisation",
       feedback="A hidden check scores three months on their own: each date's scores must depend only on that date.")
def subset(s):
    part = PANEL[PANEL["date"].isin(pd.to_datetime(["2021-08-31", "2024-02-29", "2026-09-30"]))].sample(frac=1.0, random_state=6)
    agree(s, part, FOUNDERS, INCOME, "three months of the panel, shuffled")
