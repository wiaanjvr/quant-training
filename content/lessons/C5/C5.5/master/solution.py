import cvxpy as cp
import numpy as np
import pandas as pd


def bl_portfolio(cov, w_mkt, views, erp=0.05, tau=0.05, cap=1.0):
    """Reverse optimisation, the Black-Litterman posterior, and unconstrained and long-only weights."""
    tickers = list(w_mkt.index)
    S = cov.loc[tickers, tickers].to_numpy(dtype=float)
    w = w_mkt.to_numpy(dtype=float)
    delta = erp / (w @ S @ w)
    pi = delta * S @ w
    mu = pi.copy()
    if len(views):
        P = np.zeros((len(views), len(tickers)))
        for k, (long, short) in enumerate(zip(views["long"], views["short"])):
            P[k, tickers.index(long)] = 1.0
            if isinstance(short, str) and short:
                P[k, tickers.index(short)] = -1.0
        c = views["confidence"].to_numpy(dtype=float)
        omega = np.diag((1 - c) / c * np.einsum("ij,jk,ik->i", P, tau * S, P))
        q = views["q"].to_numpy(dtype=float)
        mu = pi + tau * S @ P.T @ np.linalg.solve(P @ (tau * S) @ P.T + omega, q - P @ pi)
    x = cp.Variable(len(tickers))
    cp.Problem(cp.Maximize(mu @ x - delta / 2 * cp.quad_form(x, cp.psd_wrap(S))),
               [cp.sum(x) == 1, x >= 0, x <= cap]).solve(solver=cp.CLARABEL)
    return {"delta": float(delta), "prior": pd.Series(pi, index=tickers), "posterior": pd.Series(mu, index=tickers),
            "unconstrained": pd.Series(np.linalg.solve(delta * S, mu), index=tickers),
            "long_only": pd.Series(np.clip(x.value, 0.0, cap), index=tickers)}


securities = pd.read_csv("securities.csv").set_index("ticker")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = closes * fx[securities.loc[closes.columns, "currency"]].to_numpy()
shares = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
cov = usd.pct_change().iloc[1:].cov() * 252
caps = usd.iloc[-1] * shares.reindex(cov.index)
w_mkt = caps / caps.sum()

result = bl_portfolio(cov, w_mkt, pd.read_csv("views_revised.csv"), cap=0.15)
long_only = result["long_only"]
print(long_only[long_only > 1e-4].sort_values(ascending=False).head(8).round(4).to_dict())

FINDINGS = {
    "sbt_tilt": float(result["unconstrained"]["SBT"] - w_mkt["SBT"]),
    "elb_posterior": float(result["posterior"]["ELB"]),
    "bws_long_only": float(long_only["BWS"]),
    "qln_long_only": float(long_only["QLN"]),
    "long_only_holdings": int((long_only > 1e-4).sum()),
    "advice": "Under the mandate the views become a long-only portfolio of 43 shares: BWS goes, QLN rises to about 11% "
              "and SBT slips because Eleanor is less bullish on it than the market already is. Every weight rests on "
              "the market weights, a 5% premium, three years of covariance, the 15% cap and confidences that are "
              "judgements, and a large position in a very small company needs a liquidity check the model cannot make.",
}
print(FINDINGS)
