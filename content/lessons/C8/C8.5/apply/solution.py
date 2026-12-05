import numpy as np
import pandas as pd


def _aligned_logs(y, x):
    """Log prices on the dates both series have, in date order."""
    both = pd.concat([y, x], axis=1, join="inner").dropna().sort_index()
    return np.log(both.iloc[:, 0]), np.log(both.iloc[:, 1])


def engle_granger(y, x):
    """Engle-Granger: OLS of ln y on ln x, then a Dickey-Fuller regression without a constant on the residuals."""
    ly, lx = _aligned_logs(y, x)
    if len(ly) < 30:
        raise ValueError("Engle-Granger needs at least 30 common dates")
    X = np.column_stack([np.ones(len(lx)), lx.to_numpy()])
    (intercept, slope), *_ = np.linalg.lstsq(X, ly.to_numpy(), rcond=None)
    u = ly.to_numpy() - intercept - slope * lx.to_numpy()
    du, lag = np.diff(u), u[:-1]
    gamma = (lag @ du) / (lag @ lag)
    resid = du - gamma * lag
    se = np.sqrt(resid @ resid / (len(du) - 1) / (lag @ lag))
    t = gamma / se
    return {"slope": float(slope), "intercept": float(intercept), "t": float(t), "cointegrated": bool(t < -3.34)}


def rolling_hedge_ratio(y, x, window):
    """Slope of y's daily log returns on x's over the `window` returns ending on each date (a trailing window)."""
    ly, lx = _aligned_logs(y, x)
    ry, rx = ly.diff().iloc[1:], lx.diff().iloc[1:]
    cov = ry.rolling(window).cov(rx)
    var = rx.rolling(window).var()
    return (cov / var).iloc[window - 1:]


pairs = pd.read_csv("pairs.csv", parse_dates=["date"]).set_index("date")
commodities = pd.read_csv("commodities.csv", parse_dates=["date"])
gold = commodities[commodities["commodity"] == "gold"].set_index("date")["price_usd"]

for name, y, x in (("Selworth on Brackley", pairs["SELW"], pairs["BRKL"]), ("Pellbrook on gold", pairs["PLBK"], gold)):
    eg = engle_granger(y, x)
    ratio = rolling_hedge_ratio(y, x, 126)
    print(f"{name}: levels slope {eg['slope']:.3f}, Engle-Granger t {eg['t']:.2f} (cointegrated: {eg['cointegrated']}); "
          f"126-day hedge ratio on {ratio.index[-1].date()}: {ratio.iloc[-1]:.3f} (range {ratio.min():.3f} to {ratio.max():.3f})")
