import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect

_p = pd.read_csv("prices.csv", parse_dates=["date"])
_h = pd.read_csv("holdings.csv")
_b = _h[_h["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
_w = _b / _b.sum()
X = (_p.pivot(index="date", columns="ticker", values="close")[_w.index].pct_change().dropna() @ _w).to_numpy()
_iqr = np.quantile(X, 0.75) - np.quantile(X, 0.25)
H = 0.9 * min(X.std(ddof=1), _iqr / 1.34) * len(X) ** -0.2
GRID = np.linspace(X.min() - 0.02, X.max() + 0.02, 4001)


def _peaks(h):
    f = stats.gaussian_kde(X, bw_method=h / X.std(ddof=1))(GRID)
    return int(((f[1:-1] > f[:-2]) & (f[1:-1] > f[2:])).sum())


@check("peaks_small computed")
def e1(s):
    expect.equal(int(s.var("peaks_small")), _peaks(H / 4), what="peaks_small")


@check("area computed")
def e2(s):
    expect.close(s.var("area"), 1.0, tol=1e-4, what="area")


@check("beyond computed")
def e3(s):
    value = float(s.var("beyond"))
    want = float(stats.norm.cdf((1.5 * X.min() - X) / H).mean())
    expect.true(0 <= value < 1e-20 and abs(value - want) <= 1e-3 * want + 1e-300,
                "beyond should be the KDE's probability of a day worse than 1.5 times the worst day, at Silverman's bandwidth.")


@check("scipy_density computed")
def e4(s):
    want = stats.gaussian_kde(X, bw_method=H / X.std(ddof=1))([0.0])[0]
    expect.close(s.var("scipy_density"), want, rel=1e-6, what="scipy_density")
