import numpy as np
import pandas as pd
from scipy import stats


def monthly_var_backtest(levels):
    """The firm's monthly 95% normal VaR (250 daily returns, zero mean, sqrt(21)) against each calendar month's return."""
    ends = levels.groupby(levels.index.to_period("M")).tail(1).index
    returns = levels.pct_change()
    z95 = stats.norm.ppf(0.95)
    rows = {}
    for previous, end in zip(ends[:-1], ends[1:]):
        known = returns.loc[:previous].dropna()
        if len(known) < 250:
            continue
        var = z95 * known.iloc[-250:].std() * np.sqrt(21)
        month = levels.loc[end] / levels.loc[previous] - 1
        rows[end] = {"var": var, "return": month, "exceedance": month < -var}
    return pd.DataFrame.from_dict(rows, orient="index")


def discrete_var_es(outcomes, probabilities, confidence):
    """VaR (lower quantile of the loss) and ES of a known distribution of P&L, both as positive losses."""
    losses = -np.asarray(outcomes, dtype=float)
    probs = np.asarray(probabilities, dtype=float)
    order = np.argsort(losses)
    losses, probs = losses[order], probs[order]
    cumulative = np.cumsum(probs)
    k = int(np.searchsorted(cumulative, confidence - 1e-12))
    var = losses[k]
    beyond = losses > var
    es = ((losses[beyond] * probs[beyond]).sum() + var * (cumulative[k] - confidence)) / (1 - confidence)
    return float(var), float(es)


def kupiec_p(n, x, confidence):
    def term(count, probability):
        return count * np.log(probability) if count > 0 else 0.0

    p, phat = 1 - confidence, x / n
    lr = -2 * ((term(n - x, 1 - p) + term(x, p)) - (term(n - x, 1 - phat) + term(x, phat)))
    return float(stats.chi2.sf(lr, 1))


levels = pd.read_csv("regime_change_market.csv", parse_dates=["date"]).set_index("date")["index"]
table = monthly_var_backtest(levels)
year = table.loc["2025-06-30":"2026-05-29"]
hits = year[year["exceedance"]]
x = int(year["exceedance"].sum())

note = discrete_var_es([50_000, -600_000], [0.96, 0.04], 0.95)
pair = discrete_var_es([100_000, -550_000, -1_200_000], [0.96 ** 2, 2 * 0.96 * 0.04, 0.04 ** 2], 0.95)
FINDINGS = {
    "exceedances": x,
    "binomial_p": float(stats.binom.sf(x - 1, len(year), 0.05)),
    "kupiec_p": kupiec_p(len(year), x, 0.95),
    "average_loss": float(-hits["return"].mean()),
    "average_var": float(hits["var"].mean()),
    "note_var": note[0], "note_es": note[1], "pair_var": pair[0], "pair_es": pair[1],
    "var_subadditive": pair[0] <= 2 * note[0],
    "es_subadditive": pair[1] <= 2 * note[1],
}
print(table.round(4).to_string())
print(FINDINGS)
