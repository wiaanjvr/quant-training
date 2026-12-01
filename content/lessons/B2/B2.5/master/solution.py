# Assessment: prices and the rand together.
import numpy as np
import pandas as pd


def client_value(prices, fx, quantities, currency_index):
    """V = sum of quantity times price times the rate of each holding's currency, in the base currency."""
    return float((quantities * prices * fx[currency_index]).sum())


def value_gradient(prices, fx, quantities, currency_index):
    """(dV/dp, dV/ds): quantity times its currency's rate for each price; the local value held in each currency for each rate."""
    by_price = quantities * fx[currency_index]
    by_rate = np.bincount(currency_index, weights=quantities * prices, minlength=len(fx))
    return by_price, by_rate


def value_hessian(prices, fx, quantities, currency_index):
    """Prices first, then rates. Zero except each price's cross partial with its own currency's rate: its quantity, mirrored."""
    n, k = len(prices), len(fx)
    hessian = np.zeros((n + k, n + k))
    rows = np.arange(n)
    hessian[rows, n + currency_index] = quantities
    hessian[n + currency_index, rows] = quantities
    return hessian


def scenario_change(prices, fx, quantities, currency_index, price_moves, fx_moves):
    """Second-order Taylor estimate for proportional moves: gradient . change + change' H change / 2."""
    by_price, by_rate = value_gradient(prices, fx, quantities, currency_index)
    change = np.concatenate([prices * price_moves, fx * fx_moves])
    gradient = np.concatenate([by_price, by_rate])
    hessian = value_hessian(prices, fx, quantities, currency_index)
    curvature = (change[:, None] * hessian * change[None, :]).sum()          # sum of H_ij d_i d_j
    return float((gradient * change).sum() + 0.5 * curvature)


def market_slope(prices, fx, quantities, currency_index, betas, fx_betas):
    """dV/dtheta at theta = 0: each partial derivative times its input's rate of change with the market factor."""
    by_price, by_rate = value_gradient(prices, fx, quantities, currency_index)
    return float((by_price * prices * betas).sum() + (by_rate * fx * fx_betas).sum())


accounts = pd.read_csv("accounts.csv")
holdings = pd.read_csv("holdings.csv")
securities = pd.read_csv("securities.csv")
prices = pd.read_csv("prices.csv")
rates = pd.read_csv("fx_rates.csv")

closes = prices[prices["date"] == "2026-10-30"].set_index("ticker")["close"]
usd_per = rates[rates["date"] == "2026-10-30"].set_index("currency")["usd_per_unit"]
currencies = ["ZAR", "GBP", "USD"]
fx = np.array([1.0, usd_per["GBP"] / usd_per["ZAR"], 1 / usd_per["ZAR"]])

trust = holdings[holdings["account_id"].isin(accounts.loc[accounts["client_id"] == "C023", "account_id"])]
trust = trust.merge(securities[["ticker", "currency", "beta"]], on="ticker")
local_prices = trust["ticker"].map(closes).to_numpy()
shares = trust["quantity"].to_numpy(dtype=float)
which = trust["currency"].map({code: i for i, code in enumerate(currencies)}).to_numpy()

RAND_WEAKER = scenario_change(local_prices, fx, shares, which, np.full(len(local_prices), -0.15), np.array([0.0, 0.10, 0.10]))
MARKET_SLOPE = market_slope(local_prices, fx, shares, which, trust["beta"].to_numpy(), np.array([0.0, -0.6, -0.6]))
print(f"Value ZAR {client_value(local_prices, fx, shares, which):,.0f}; rand weaker and shares down 15%: ZAR {RAND_WEAKER:,.0f}")
print(f"Market slope ZAR {MARKET_SLOPE:,.0f} per unit of the market factor")
