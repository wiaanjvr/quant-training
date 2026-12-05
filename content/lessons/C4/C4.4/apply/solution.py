import numpy as np
import pandas as pd


def effective_holdings(weights):
    """One over the sum of squared weights, after scaling them to sum to one."""
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    return float(1 / np.sum(w**2))


def effective_bets(weights, cov):
    """One over the sum of squared variance shares along the principal components of cov."""
    w = weights.reindex(cov.index).to_numpy(dtype=float)
    w = w / w.sum()
    sigma = cov.to_numpy(dtype=float)
    values, vectors = np.linalg.eigh(sigma)
    shares = values * (vectors.T @ w) ** 2 / (w @ sigma @ w)
    return float(1 / np.sum(shares**2))


def single_index(returns, market, periods_per_year=12):
    """Beta, R-squared and annualised systematic and idiosyncratic volatility of each column against the market."""
    joined = returns.join(market.rename("_market"), how="inner").dropna()
    market_returns = joined.pop("_market")
    m_centred = market_returns - market_returns.mean()
    rows = {}
    for asset in joined.columns:
        r_centred = joined[asset] - joined[asset].mean()
        beta = float((r_centred * m_centred).sum() / (m_centred**2).sum())
        residual = r_centred - beta * m_centred
        rows[asset] = {
            "beta": beta,
            "r_squared": float(beta**2 * market_returns.var() / joined[asset].var()),
            "systematic_vol": float(abs(beta) * market_returns.std() * np.sqrt(periods_per_year)),
            "idiosyncratic_vol": float(residual.std() * np.sqrt(periods_per_year)),
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def family_profile(holdings, closes, market):
    """One page of diversification numbers for a family's holdings."""
    values = holdings.set_index("ticker")["value_zar"]
    weights = values / values.sum()
    returns = closes[weights.index].pct_change().iloc[1:]
    cov = returns.cov() * 12
    w = weights.reindex(cov.index)
    portfolio = (returns @ w).to_frame("portfolio")
    own = single_index(portfolio, market).loc["portfolio"]
    sectors = holdings.set_index("ticker")["sector"]
    return {
        "volatility": float(np.sqrt(w @ cov @ w)),
        "r_squared": float(own["r_squared"]),
        "idiosyncratic_vol": float(own["idiosyncratic_vol"]),
        "effective_holdings": effective_holdings(weights),
        "effective_bets": effective_bets(weights, cov),
        "banks_and_miners": float(weights[sectors.isin(["Financials", "Materials"])].sum()),
    }


holdings = pd.read_csv("venter_holdings.csv")
closes = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date")
market = pd.read_csv("zar_market.csv", parse_dates=["date"]).set_index("date")["market"]
print({k: round(v, 4) for k, v in family_profile(holdings, closes, market).items()})
largest = holdings.nlargest(5, "value_zar")["ticker"]
print(single_index(closes[largest].pct_change().iloc[1:], market).round(4))
