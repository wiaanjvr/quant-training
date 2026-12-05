import numpy as np
import pandas as pd


def kde_sample(data, bandwidth, size, rng):
    """Draws from the Gaussian KDE: an observation chosen at random plus a normal step of size bandwidth."""
    x = np.asarray(data, dtype=float)
    picks = x[rng.integers(0, len(x), size=size)]
    return picks + bandwidth * rng.standard_normal(size)


def matched_sample(data, bandwidth, size, rng):
    """KDE draws shrunk towards the data's mean so that their variance (on n) is the data's, in expectation."""
    x = np.asarray(data, dtype=float)
    mean, variance = x.mean(), x.var()
    draws = kde_sample(x, bandwidth, size, rng)
    return mean + (draws - mean) / np.sqrt(1 + bandwidth**2 / variance)


def one_year_outcomes(data, bandwidth, n_paths, rng):
    """Compounded return of 252 independent matched daily draws, one per path."""
    days = matched_sample(data, bandwidth, (n_paths, 252), rng)
    return np.prod(1 + days, axis=1) - 1


prices = pd.read_csv("prices.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv")
book = holdings[holdings["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
weights = book / book.sum()
closes = prices.pivot(index="date", columns="ticker", values="close")[weights.index]
okafor = (closes.pct_change().dropna() @ weights).to_numpy()

bandwidth = 0.0032
outcomes = one_year_outcomes(okafor, bandwidth, 20_000, np.random.default_rng(20261201))
FINDINGS = {
    "sd_inflation": float(np.sqrt(1 + bandwidth**2 / okafor.var())),
    "median_outcome": float(np.median(outcomes)),
    "outcome_5pct": float(np.quantile(outcomes, 0.05)),
    "p_loss_over_10pct": float(np.mean(outcomes < -0.10)),
    "what_it_is_not": "These are the last three years' days reshuffled into independent years, gross of fees: they "
                      "ignore clustering and regimes, cannot produce a day much worse than the worst seen, and are "
                      "not a forecast of next year.",
}
print(FINDINGS)
