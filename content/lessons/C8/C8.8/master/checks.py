import numpy as np
import pandas as pd

from qcheck import check, expect, short

LOCAL = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FX["USD"] = 1.0
CUR = pd.read_csv("securities.csv").set_index("ticker")["currency"]
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
ENVS = ("bear", "calm_bull", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis")
FIELDS = {"annual": "number", "t": "number", "max_drawdown": "number", "worst_month": "number", "env_annual_min": "number",
          "env_annual_max": "number", "env_negative": "number", "beta_gap_corr": "number", "beta_gap_after_falls": "number",
          "evidence_of_momentum": "bool", "explanation": "text"}


def usd(local):
    return pd.DataFrame(local.to_numpy() * FX.reindex(local.index)[CUR[local.columns]].to_numpy(), index=local.index, columns=local.columns)


def env_prices(name):
    e = pd.read_parquet(f"{name}_prices.parquet")
    e["date"] = pd.to_datetime(e["date"])
    return usd(e.pivot(index="date", columns="ticker", values="close"))


def ends(index):
    return pd.DatetimeIndex(pd.Series(index, index=index).groupby(index.to_period("M")).max().to_numpy())


def ref_spread(prices, lookback=6, skip=1, n=12):
    me = ends(prices.index)
    v = prices.loc[me].to_numpy()
    out = {}
    for i in range(lookback, len(v) - 1):
        s = v[i - skip] / v[i - lookback] - 1
        if np.isnan(s).any():
            continue
        order = np.argsort(s, kind="stable")
        r = v[i + 1] / v[i] - 1
        out[me[i + 1]] = r[order[-n:]].mean() - r[order[:n]].mean()
    return pd.Series(out)


def ref_gap(prices, market, lookback=6, skip=1, n=12, window=126):
    me = ends(prices.index)
    v = prices.loc[me].to_numpy()
    r = prices.pct_change(fill_method=None).to_numpy()
    m = market.reindex(prices.index).pct_change().to_numpy()
    out = {}
    for i in range(lookback, len(v)):
        s = v[i - skip] / v[i - lookback] - 1
        j = prices.index.get_loc(me[i])
        if np.isnan(s).any() or j < window:
            continue
        rr, mm = r[j - window + 1:j + 1], m[j - window + 1:j + 1]
        beta = np.array([np.cov(rr[:, a], mm, ddof=1)[0, 1] for a in range(rr.shape[1])]) / np.var(mm, ddof=1)
        order = np.argsort(s, kind="stable")
        out[me[i]] = beta[order[-n:]].mean() - beta[order[:n]].mean()
    return pd.Series(out)


USD = usd(LOCAL)
SPREAD = ref_spread(USD)
GROWTH = (1 + SPREAD).cumprod()
ENV = {name: 12 * ref_spread(env_prices(name)).mean() for name in ENVS}
GAP = ref_gap(USD, INDEX)
LEVEL = INDEX.loc[ends(INDEX.index)]
PAST = (LEVEL / LEVEL.shift(6) - 1).reindex(GAP.index)


def same_series(got, ref, label):
    expect.true(isinstance(got, pd.Series), f"`{label}` should return a Series indexed by date; it returned {short(got)}.")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index), f"`{label}` should have {len(ref)} values from {ref.index[0].date()}; it has {len(got)}"
                + (f" from {pd.Timestamp(got.index[0]).date()}." if len(got) else "."))
    expect.seq_close(list(got.to_numpy(float)), list(ref.to_numpy()), tol=1e-9, what=label)


@check("momentum_spread on the sixty shares", concept="port.momentum_factor",
       feedback="Month-end closes (the last date of each month); scores P(t - skip) / P(t - lookback) - 1; the top n minus "
       "the bottom n by rank(method='first'), earned over the next month and dated by it.")
def spread_v1(s):
    same_series(s.call("momentum_spread", USD, 6, 1, 12), SPREAD, "momentum_spread(usd_prices, 6, 1, 12)")


@check("beta_gap: the winners' beta minus the losers'", concept="qr.momentum_crashes",
       feedback="At each month end with all scores: each share's beta over the `window` daily returns ending that day "
       "(sample covariance with the market's daily return over its sample variance), mean over the top n minus the "
       "bottom n.")
def gap_v1(s):
    same_series(s.call("beta_gap", USD, INDEX, 6, 1, 12, 126), GAP, "beta_gap(usd_prices, index, 6, 1, 12, 126)")


@check("No look-ahead in the beta gap", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the prices and the index at several month ends. Betas use the window ending on the "
       "formation day, and month ends come from the dates you were given.")
def auditor(s):
    s.expect_no_lookahead("beta_gap", USD.copy(), INDEX.copy(), 6, 1, 12, 126)


@check("FINDINGS: the sixty shares", concept="qr.backtest_metrics",
       feedback="12 x the mean monthly spread and its t (ddof=1); the drawdown of the growth of one unit; the worst month.")
def findings_v1(s):
    f = s.findings(FIELDS)
    expect.close(f["annual"], 12 * SPREAD.mean(), kind="numerical", what='FINDINGS["annual"]')
    expect.close(f["t"], SPREAD.mean() / SPREAD.std(ddof=1) * np.sqrt(len(SPREAD)), kind="numerical", what='FINDINGS["t"]')
    expect.close(f["max_drawdown"], (GROWTH / GROWTH.cummax() - 1).min(), kind="numerical", what='FINDINGS["max_drawdown"]')
    expect.close(f["worst_month"], SPREAD.min(), kind="numerical", what='FINDINGS["worst_month"]')


@check("FINDINGS: the six other histories", concept="qr.time_series_momentum",
       feedback="The same rule on each environment's closes converted to US dollars: 12 x its mean; the lowest, the "
       "highest and how many are below zero.")
def findings_env(s):
    f = s.findings(FIELDS)
    expect.close(f["env_annual_min"], min(ENV.values()), kind="numerical", what='FINDINGS["env_annual_min"]')
    expect.close(f["env_annual_max"], max(ENV.values()), kind="numerical", what='FINDINGS["env_annual_max"]')
    expect.close(f["env_negative"], sum(v < 0 for v in ENV.values()), tol=0, what='FINDINGS["env_negative"]')


@check("FINDINGS: the crash exposure", concept="qr.momentum_crashes",
       feedback="The index's return over the six month ends to each formation date, beside that date's beta gap: their "
       "correlation, and the mean gap where that return is negative.")
def findings_gap(s):
    f = s.findings(FIELDS)
    expect.close(f["beta_gap_corr"], np.corrcoef(GAP, PAST)[0, 1], kind="numerical", what='FINDINGS["beta_gap_corr"]')
    expect.close(f["beta_gap_after_falls"], GAP[PAST < 0].mean(), kind="numerical", what='FINDINGS["beta_gap_after_falls"]')


@check("The verdict follows from the evidence", concept="qr.time_series_momentum",
       feedback="A t of about 2 from one path, picked among lookbacks, that the same rule fails to repeat on most other "
       "histories of the same market is not evidence of a premium.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["evidence_of_momentum"], f'`FINDINGS["evidence_of_momentum"]`: the rule lost money on '
                f'{sum(v < 0 for v in ENV.values())} of six other histories of this market.')


@check("report.md: evidence and limitations, with the figures", concept="qr.momentum_crashes",
       feedback="Your code must write report.md with sections headed Evidence and Limitations (30 words each at least), "
       "stating the annual return on the sixty shares, the lowest and highest on the environments, and the beta gap's "
       "correlation with the market's past six months.")
def report(s):
    s.report(["Evidence", "Limitations"])
    s.expect_figures_reported({"the annual return": 12 * SPREAD.mean(), "the lowest environment": min(ENV.values()),
                               "the highest environment": max(ENV.values()), "the correlation": np.corrcoef(GAP, PAST)[0, 1]})


@check("Hidden check", hidden=True, category="correctness", concept="port.momentum_factor",
       feedback="A hidden check runs momentum_spread on a market you have not seen with another lookback and portfolio "
       "size: the arguments, not this market, set the months and the names held.")
def other_spread(s):
    prices = env_prices("calm_bull")
    same_series(s.call("momentum_spread", prices, 3, 1, 10), ref_spread(prices, 3, 1, 10), "momentum_spread(another_market, 3, 1, 10)")


@check("Hidden check", hidden=True, category="edge", concept="qr.momentum_crashes",
       feedback="A hidden check runs beta_gap on another market with a shorter beta window and a different market series: "
       "the window and the market must come from the arguments.")
def other_gap(s):
    mk = pd.read_csv("regime_change_market.csv", parse_dates=["date"]).set_index("date")["index"]
    prices = env_prices("regime_change")
    same_series(s.call("beta_gap", prices, mk, 6, 1, 15, 63), ref_gap(prices, mk, 6, 1, 15, 63), "beta_gap(another_market, its_index, 6, 1, 15, 63)")
