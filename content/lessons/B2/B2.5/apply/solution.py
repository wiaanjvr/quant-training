# Which fund adds the most risk? fund_returns, portfolio_volatility, volatility_gradient, directional_change,
# riskiest_increase, and at least two test_ functions, to Naledi's specification.
import numpy as np
import pandas as pd

FUNDS = ["MWEI", "HAEF", "SGBE", "KGLD"]
WEIGHTS = np.array([0.40, 0.15, 0.35, 0.10])


def fund_returns(fund_prices, funds):
    """Simple daily returns from net asset values: dates (from the second) by funds, in the order given."""
    navs = fund_prices.pivot(index="date", columns="fund_id", values="nav")[funds]
    return navs.pct_change(fill_method=None).iloc[1:]


def portfolio_volatility(weights, returns):
    """sqrt(252) times the sample standard deviation (ddof=1) of the portfolio's daily returns."""
    daily = (returns.to_numpy() * np.asarray(weights, dtype=float)).sum(axis=1)
    return float(np.sqrt(252) * daily.std(ddof=1))


def volatility_gradient(weights, returns):
    """d sigma / d w_i = 252 Cov(x_i, x_p) / sigma_p: the chain rule through the returns, the variance and the root."""
    X = returns.to_numpy()
    daily = (X * np.asarray(weights, dtype=float)).sum(axis=1)
    centred = X - X.mean(axis=0)
    covariances = (centred * (daily - daily.mean())[:, None]).sum(axis=0) / (len(daily) - 1)
    return 252 * covariances / portfolio_volatility(weights, returns)


def directional_change(weights, returns, direction):
    """Rate of change of the volatility along `direction`: the gradient dotted with it."""
    return float((volatility_gradient(weights, returns) * np.asarray(direction, dtype=float)).sum())


def riskiest_increase(weights, returns, funding):
    """The fund whose increase raises volatility fastest, paid for from cash or by selling the others pro rata."""
    weights = np.asarray(weights, dtype=float)
    rates = []
    for i in range(len(weights)):
        if funding == "cash":
            direction = np.zeros(len(weights))
        elif funding == "pro_rata":
            direction = -weights / (1 - weights[i])
        else:
            raise ValueError("funding must be 'cash' or 'pro_rata'")
        direction[i] = 1.0
        rates.append(directional_change(weights, returns, direction))
    return returns.columns[int(np.argmax(rates))]


def test_euler_identity():
    returns = fund_returns(pd.read_csv("fund_prices.csv"), FUNDS)
    total = (WEIGHTS * volatility_gradient(WEIGHTS, returns)).sum()
    assert abs(total - portfolio_volatility(WEIGHTS, returns)) < 1e-10


def test_matches_central_difference():
    returns = fund_returns(pd.read_csv("fund_prices.csv"), FUNDS)
    grad = volatility_gradient(WEIGHTS, returns)
    for i in range(len(WEIGHTS)):
        step = np.zeros(len(WEIGHTS))
        step[i] = 1e-6
        numeric = (portfolio_volatility(WEIGHTS + step, returns) - portfolio_volatility(WEIGHTS - step, returns)) / 2e-6
        assert abs(grad[i] - numeric) < 1e-7


returns = fund_returns(pd.read_csv("fund_prices.csv"), FUNDS)
print(f"Volatility {portfolio_volatility(WEIGHTS, returns):.4%}")
print(dict(zip(FUNDS, volatility_gradient(WEIGHTS, returns).round(4))))
print("From cash:", riskiest_increase(WEIGHTS, returns, "cash"), "| pro rata:", riskiest_increase(WEIGHTS, returns, "pro_rata"))
