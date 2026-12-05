import numpy as np
import pandas as pd


def view_matrices(views, cov, tau=0.05):
    """P, Q and the firm's confidence-based Omega for a table of absolute and relative views."""
    names = list(views["view"])
    P = pd.DataFrame(0.0, index=names, columns=cov.columns)
    for name, long, short in zip(names, views["long"], views["short"]):
        P.loc[name, long] = 1.0
        if isinstance(short, str) and short:
            P.loc[name, short] = -1.0
    confidence = views["confidence"].to_numpy(dtype=float)
    if np.any(confidence <= 0) or np.any(confidence > 1):
        raise ValueError("every confidence must be in (0, 1]")
    Pm = P.to_numpy()
    variances = (1 - confidence) / confidence * np.einsum("ij,jk,ik->i", Pm, tau * cov.to_numpy(dtype=float), Pm)
    Q = pd.Series(views["q"].to_numpy(dtype=float), index=names)
    return P, Q, pd.DataFrame(np.diag(variances), index=names, columns=names)


securities = pd.read_csv("securities.csv").set_index("ticker")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = closes * fx[securities.loc[closes.columns, "currency"]].to_numpy()
shares = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
cov = usd.pct_change().iloc[1:].cov() * 252
S = cov.to_numpy()
caps = usd.iloc[-1] * shares.reindex(cov.index)
w_mkt = (caps / caps.sum()).to_numpy()
delta = 0.05 / (w_mkt @ S @ w_mkt)
pi = delta * S @ w_mkt

views = pd.read_csv("views.csv")
P, Q, omega = view_matrices(views, cov)
Pm, tau = P.to_numpy(), 0.05
mu = pi + tau * S @ Pm.T @ np.linalg.solve(Pm @ (tau * S) @ Pm.T + omega.to_numpy(), Q.to_numpy() - Pm @ pi)
w_bl = np.linalg.solve(delta * S, mu)
tilt = pd.Series(w_bl - w_mkt, index=cov.index)
in_views = (P != 0).any(axis=0)
print(tilt[in_views].round(4).to_dict())

FINDINGS = {
    "bws_posterior": float(mu[list(cov.index).index("BWS")]),
    "bws_tilt": float(tilt["BWS"]),
    "tmh_tilt": float(tilt["TMH"]),
    "sbt_tilt": float(tilt["SBT"]),
    "other_weights_unchanged": bool(tilt[~in_views].abs().max() < 1e-9),
    "cash": float(1 - w_bl.sum()),
    "advice": "The portfolio now leans away from BWS, TMH and HLD and towards QLN and SBT, each by as much as Eleanor's "
              "confidence allows, and leaves the other fifty-four shares at market weight. It rests on the market "
              "weights, a 5% premium, three years of covariance and four judgements of confidence, and its short "
              "positions mean it is a direction for the mandate to shape, not a portfolio to hold.",
}
print(FINDINGS)
