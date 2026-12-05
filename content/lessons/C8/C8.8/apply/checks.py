import numpy as np
import pandas as pd

from qcheck import backtest, check, expect, short

PANEL = pd.read_parquet("research_panel.parquet")
R = PANEL.pivot(index="return_date", columns="company_id", values="next_return").sort_index()
SIGNALS = PANEL.drop(columns=["next_return", "return_date"])
FIELDS = {"mom_spread": "number", "mom_t": "number", "rev_spread": "number", "rev_t": "number", "rev_turnover": "number",
          "rev_break_even_bps": "number", "cheapness_phi": "number", "cheapness_half_life": "number",
          "momentum_works_here": "bool", "explanation": "text"}


def ref_reversal(frame, returns):
    rows = []
    for d, g in frame.groupby("date"):
        if d not in returns.index:
            continue
        ids = np.sort(g["company_id"].to_numpy())
        last = returns.loc[d].reindex(ids).to_numpy()
        ok = ~np.isnan(last)
        rows.append(pd.DataFrame({"date": d, "company_id": ids[ok], "reversal": -last[ok]}))
    return pd.concat(rows, ignore_index=True)


REV = ref_reversal(SIGNALS, R)


def ref_legs(frame, column):
    """Per date: rank first in company order, cut at the 20% and 80% quantiles of the ranks."""
    out = {}
    for d, g in frame[frame[column].notna()].groupby("date"):
        g = g.sort_values("company_id")
        rank = g[column].rank(method="first").to_numpy()
        edges = np.quantile(np.arange(1, len(g) + 1), [0.2, 0.8])
        out[d] = (g["company_id"].to_numpy()[rank > edges[1]], g["company_id"].to_numpy()[rank <= edges[0]])
    return out


def ref_spread(frame, column):
    nxt = dict(zip(PANEL["date"], PANEL["return_date"]))
    vals = {}
    for d, (top, bottom) in ref_legs(frame, column).items():
        r = R.loc[nxt[d]]
        vals[nxt[d]] = r[top].mean() - r[bottom].mean()
    return pd.Series(vals).sort_index()


MOM = ref_spread(SIGNALS, "mom")
RV = ref_spread(REV, "reversal")
W = {}
for d, (top, bottom) in ref_legs(REV, "reversal").items():
    row = pd.Series(0.0, index=R.columns)
    row[top] = 1 / len(top)
    row[bottom] = -1 / len(bottom)
    W[d] = row
W = pd.DataFrame(W).T
RUN = backtest(W, R, 0.0, periods_per_year=12)
TURN = RUN["turnover"].loc[R.index[R.index > W.index[0]]].mean()


def cheapness():
    c = PANEL.loc[PANEL["bm"] > 0, ["date", "company_id", "bm"]].copy()
    c["l"] = np.log(c["bm"])
    c["dev"] = c["l"] - c["company_id"].map(c.groupby("company_id")["l"].mean())
    dates = sorted(PANEL["date"].unique())
    prev_date = dict(zip(dates[1:], dates[:-1]))
    c["prev_date"] = c["date"].map(prev_date)
    m = c.merge(c[["date", "company_id", "dev"]].rename(columns={"date": "prev_date", "dev": "prev"}), on=["prev_date", "company_id"])
    phi = np.polyfit(m["prev"].to_numpy(), m["dev"].to_numpy(), 1)[0]
    return phi, np.log(0.5) / np.log(phi)


PHI, HALF = cheapness()


def t_of(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x))


@check("reversal_scores: minus the return of the month just ended", concept="qr.mean_reversion",
       feedback="On each date t, a company's return over the month ending t is the row of `returns` dated t; the score is "
       "minus that return, for companies on the panel that date that have one, sorted by date and company_id.")
def scores(s):
    got = s.call("reversal_scores", SIGNALS, R)
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["date", "company_id", "reversal"],
                f"`reversal_scores(panel, returns)` should return exactly the columns date, company_id, reversal; it returned {short(got)}.")
    expect.equal(len(got), len(REV), what="len(reversal_scores(panel, returns))")
    g = got.reset_index(drop=True)
    expect.true(g[["date", "company_id"]].equals(REV[["date", "company_id"]]), "`reversal_scores(panel, returns)` should have one row per "
                "company-date with a return for the month just ended, sorted by date then company_id.")
    expect.true(np.allclose(g["reversal"], REV["reversal"], rtol=1e-12), "`reversal_scores(panel, returns)` has the right rows but wrong values.")


@check("No look-ahead in the reversal scores", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the panel and the returns at several dates. A score dated t uses the return earned in "
       "the month ending t (the row dated t), never the next month's.")
def auditor(s):
    recent = SIGNALS.loc[SIGNALS["date"] >= "2024-06-28", ["date", "company_id", "mcap"]].copy()
    s.expect_no_lookahead("reversal_scores", recent, R[R.index >= "2024-06-28"].copy(), date_column="date")


@check("FINDINGS: 12-1 momentum in the screening universe", concept="port.momentum_factor",
       feedback="Quintiles of `mom` on each date (qcut of rank(method='first') in company order), equal-weighted mean "
       "next_return, top minus bottom; 12 times the mean and its t over the months it exists.")
def findings_mom(s):
    f = s.findings(FIELDS)
    expect.close(f["mom_spread"], 12 * MOM.mean(), kind="numerical", what='FINDINGS["mom_spread"]')
    expect.close(f["mom_t"], t_of(MOM), kind="numerical", what='FINDINGS["mom_t"]')


@check("FINDINGS: the one-month reversal", concept="qr.mean_reversion",
       feedback="The same quintile spread on the reversal score: quintile 5 holds last month's biggest losers.")
def findings_rev(s):
    f = s.findings(FIELDS)
    expect.close(f["rev_spread"], 12 * RV.mean(), kind="numerical", what='FINDINGS["rev_spread"]')
    expect.close(f["rev_t"], t_of(RV), kind="numerical", what='FINDINGS["rev_t"]')


@check("FINDINGS: what the reversal must trade", concept="qr.net_of_cost",
       feedback="Weights +1/n on quintile 5 and -1/n on quintile 1 each month through the engine; the mean turnover over "
       "the months it holds positions; break-even = annual spread over (12 x turnover), in bps.")
def findings_turnover(s):
    f = s.findings(FIELDS)
    expect.close(f["rev_turnover"], TURN, kind="numerical", what='FINDINGS["rev_turnover"]')
    expect.close(f["rev_break_even_bps"], 12 * RV.mean() / (12 * TURN) * 1e4, kind="numerical", what='FINDINGS["rev_break_even_bps"]')


@check("FINDINGS: how fast cheapness corrects", concept="qr.autocorrelation",
       feedback="ln(bm) where bm > 0, minus the company's own mean; each pair of consecutive formation dates for the same "
       "company; one pooled OLS with an intercept; phi is the slope.")
def findings_half_life(s):
    f = s.findings(FIELDS)
    expect.close(f["cheapness_phi"], PHI, kind="numerical", what='FINDINGS["cheapness_phi"]')
    expect.close(f["cheapness_half_life"], HALF, kind="numerical", what='FINDINGS["cheapness_half_life"]')


@check("The verdict follows from the evidence", concept="qr.time_series_momentum",
       feedback="Momentum 'works' only if its spread is positive and significant.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["momentum_works_here"], f'`FINDINGS["momentum_works_here"]`: the 12-1 spread is {12 * MOM.mean():.4f} a year, t {t_of(MOM):.2f}.')


@check("Neither input is changed", category="quality", concept="qr.mean_reversion",
       feedback="Stack, merge and sort copies.")
def no_mutation(s):
    s.expect_no_mutation("reversal_scores", SIGNALS[SIGNALS["date"] >= "2026-01-30"].copy(), R.copy())


@check("Hidden check", hidden=True, category="edge", concept="qr.mean_reversion",
       feedback="A hidden check passes rows in shuffled order with a returns table that lacks some companies and months: "
       "a company with no return for the month just ended gets no score, and the output is sorted.")
def shuffled(s):
    part = SIGNALS[SIGNALS["date"].isin(pd.to_datetime(["2021-05-31", "2023-03-31", "2025-11-28"]))].sample(frac=1.0, random_state=5)
    returns = R.drop(columns=R.columns[::5])
    ref = ref_reversal(part, returns)
    got = s.call("reversal_scores", part, returns)
    expect.true(isinstance(got, pd.DataFrame) and len(got) == len(ref), f"`reversal_scores(shuffled, fewer_returns)` should have {len(ref)} rows.")
    g = got.reset_index(drop=True)
    expect.true(g[["date", "company_id"]].equals(ref[["date", "company_id"]]) and np.allclose(g["reversal"], ref["reversal"]),
                "`reversal_scores(shuffled, fewer_returns)` differs from the reference.")
