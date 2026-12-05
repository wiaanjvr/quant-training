import numpy as np
import pandas as pd

from qcheck import check, expect, short

HOLD = pd.read_csv("venter_holdings.csv")
CLOSES = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date")
MARKET = pd.read_csv("zar_market.csv", parse_dates=["date"]).set_index("date")["market"]
RET = CLOSES.pct_change().iloc[1:]
COLS = ["beta", "r_squared", "systematic_vol", "idiosyncratic_vol"]


def reference(returns, market, ppy=12):
    """lstsq with a column of ones, on the dates both have."""
    m = market.reindex(returns.index)
    out = {}
    for asset in returns.columns:
        ok = returns[asset].notna() & m.notna()
        y, x = returns.loc[ok, asset].to_numpy(), m[ok].to_numpy()
        X = np.column_stack([np.ones(len(x)), x])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ coef
        out[asset] = [coef[1], coef[1] ** 2 * x.var(ddof=1) / y.var(ddof=1), abs(coef[1]) * x.std(ddof=1) * np.sqrt(ppy),
                      resid.std(ddof=1) * np.sqrt(ppy)]
    return pd.DataFrame.from_dict(out, orient="index", columns=COLS)


def reference_profile(holdings):
    v = holdings.set_index("ticker")["value_zar"]
    w = v / v.sum()
    r = CLOSES[w.index].pct_change().iloc[1:]
    cov = r.cov().to_numpy() * 12
    wv = w.to_numpy()
    port = pd.DataFrame({"p": r.to_numpy() @ wv}, index=r.index)
    own = reference(port, MARKET).loc["p"]
    lam, vec = np.linalg.eigh(cov)
    shares = lam * (vec.T @ wv) ** 2 / (wv @ cov @ wv)
    sector = holdings.set_index("ticker")["sector"]
    return {"volatility": float(np.sqrt(wv @ cov @ wv)), "r_squared": own["r_squared"], "idiosyncratic_vol": own["idiosyncratic_vol"],
            "effective_holdings": 1 / float((w**2).sum()), "effective_bets": 1 / float(np.sum(shares**2)),
            "banks_and_miners": float(w[sector.isin(["Financials", "Materials"])].sum())}


def table(s, returns, market, label):
    got = s.call("single_index", returns, market)
    expect.true(isinstance(got, pd.DataFrame) and set(COLS) <= set(got.columns),
                f"`single_index({label})` should return a DataFrame with columns {COLS}, but it returned {short(got)}.")
    expect.true(list(got.index) == list(returns.columns),
                f"`single_index({label})` should have one row per column of returns, in order; it has {list(got.index)[:4]}...")
    return got


def table_ok(s, returns, market, label):
    got, ref = table(s, returns, market, label), reference(returns, market)
    for col in COLS:
        expect.seq_close(got[col].to_numpy(dtype=float), list(ref[col]), tol=1e-10, what=f"single_index({label})['{col}']")
    return got


@check("Beta, R-squared and the two volatilities for every holding", concept="port.systematic_idiosyncratic",
       feedback="OLS with an intercept: beta = Cov(r, m) / Var(m); R-squared = beta^2 Var(m) / Var(r); systematic "
       "volatility = |beta| x std(m) x sqrt(12); idiosyncratic = std(residuals) x sqrt(12), all with ddof=1.")
def all_holdings(s):
    table_ok(s, RET, MARKET, "returns, market")


@check("Systematic and idiosyncratic variances add up", category="numerical", concept="port.systematic_idiosyncratic",
       feedback="With sample variances throughout, Var(r) = beta^2 Var(m) + Var(residuals) exactly. If yours do not add "
       "up, the variances are computed with different ddof or on different dates.")
def adds_up(s):
    got = table(s, RET, MARKET, "returns, market")
    total = (RET.std() * np.sqrt(12)) ** 2
    expect.seq_close((got["systematic_vol"] ** 2 + got["idiosyncratic_vol"] ** 2).to_numpy(dtype=float), list(total), tol=1e-12,
                     what="systematic_vol^2 + idiosyncratic_vol^2")


@check("The market is matched by date", category="edge", concept="fin.indices",
       feedback="The index may cover other dates, or come in another order: join it to the returns by date, and use only "
       "the dates both have.")
def by_date(s):
    longer = pd.concat([MARKET, pd.Series([0.05, -0.03], index=pd.to_datetime(["2020-11-30", "2020-12-31"]))])
    sub = RET.iloc[10:40, :6]
    table_ok(s, sub, longer.sample(frac=1.0, random_state=5), "some_returns, shuffled_longer_market")


@check("The Venter family's profile", concept="port.diversification",
       feedback="Weights from the rand values; the portfolio's own monthly return series for the regression; the annualised "
       "covariance for volatility and effective bets; Financials and Materials for the sector share.")
def profile(s):
    got = s.call("family_profile", HOLD, CLOSES, MARKET)
    ref = reference_profile(HOLD)
    expect.true(isinstance(got, dict) and set(ref) <= set(got),
                f"`family_profile(...)` should return a dict with {sorted(ref)}, but it returned {short(got)}.")
    for key, value in ref.items():
        expect.close(got[key], value, rel=1e-8, what=f"family_profile(...)['{key}']")


@check("The same family with equal amounts in every share", category="edge", concept="port.effective_bets",
       feedback="Equal values in 45 shares make 45 effective holdings; every other figure changes with the weights.")
def equal_amounts(s):
    even = HOLD.assign(value_zar=1_000_000.0)
    got = s.call("family_profile", even, CLOSES, MARKET)
    ref = reference_profile(even)
    for key in ("effective_holdings", "idiosyncratic_vol", "effective_bets"):
        expect.close(got[key], ref[key], rel=1e-8, what=f"family_profile(equal amounts)['{key}']")


@check("Nothing passed in is changed", category="quality", concept="port.systematic_idiosyncratic",
       feedback="Join, centre and weight into new objects; never add a column to the tables you were given.")
def no_mutation(s):
    s.expect_no_mutation("single_index", RET.iloc[:, :5].copy(), MARKET.copy())
    s.expect_no_mutation("family_profile", HOLD.copy(), CLOSES.copy(), MARKET.copy())


@check("One column, such as a portfolio's own returns", category="edge", concept="port.systematic_idiosyncratic",
       feedback="A one-column DataFrame is just a table with one asset: the same regression, one row out.")
def one_column(s):
    w = HOLD.set_index("ticker")["value_zar"]
    port = (RET[w.index] @ (w / w.sum())).to_frame("portfolio")
    table_ok(s, port, MARKET, "portfolio_returns, market")
