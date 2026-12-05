import numpy as np
import pandas as pd


def diversification_report(returns, weights, market, periods_per_year):
    """Volatility, market R-squared, idiosyncratic volatility, effective holdings and effective bets."""
    w = weights.reindex(returns.columns).fillna(0.0)
    w = w / w.sum()
    cov = returns.cov().to_numpy() * periods_per_year
    vector = w.to_numpy()
    variance = float(vector @ cov @ vector)

    joined = pd.DataFrame({"portfolio": returns @ w, "market": market}).dropna()
    m_centred = joined["market"] - joined["market"].mean()
    p_centred = joined["portfolio"] - joined["portfolio"].mean()
    beta = float((p_centred * m_centred).sum() / (m_centred**2).sum())
    residual = p_centred - beta * m_centred

    eigenvalues, vectors = np.linalg.eigh(cov)
    shares = eigenvalues * (vectors.T @ vector) ** 2 / variance
    return {
        "volatility": float(np.sqrt(variance)),
        "r_squared": float(beta**2 * joined["market"].var() / joined["portfolio"].var()),
        "idiosyncratic_vol": float(residual.std() * np.sqrt(periods_per_year)),
        "effective_holdings": float(1 / np.sum(vector**2)),
        "effective_bets": float(1 / np.sum(shares**2)),
    }


holdings = pd.read_csv("venter_holdings.csv").set_index("ticker")
returns = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date").pct_change().iloc[1:]
market = pd.read_csv("zar_market.csv", parse_dates=["date"]).set_index("date")["market"]

current = holdings["value_zar"] / holdings["value_zar"].sum()
concentrated = holdings["sector"].isin(["Financials", "Materials"])
PROPOSAL = pd.Series(np.where(concentrated, 0.25 / concentrated.sum(), 0.05), index=holdings.index)
assert abs(PROPOSAL.sum() - 1) < 1e-12 and PROPOSAL.max() <= 0.05 and PROPOSAL.min() >= 0

now = diversification_report(returns, current, market, 12)
new = diversification_report(returns, PROPOSAL, market, 12)
FINDINGS = {
    "current_idiosyncratic": now["idiosyncratic_vol"],
    "proposal_idiosyncratic": new["idiosyncratic_vol"],
    "current_bets": now["effective_bets"],
    "proposal_bets": new["effective_bets"],
    "proposal_banks_and_miners": float(PROPOSAL[concentrated].sum()),
    "advice": "Your portfolio's risk beyond the market comes mostly from holding banks and miners that move together. "
              "Holding more of the shares you own outside those two sectors cuts that risk sharply, though it does not "
              "protect you from a fall in the Johannesburg market as a whole.",
}
print({k: round(v, 4) if isinstance(v, float) else v for k, v in FINDINGS.items()})
