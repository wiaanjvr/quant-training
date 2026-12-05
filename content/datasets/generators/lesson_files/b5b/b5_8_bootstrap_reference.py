"""B5.8 Apply: reference endpoints of the bootstrap interval for the one-in-fifty-year loss at the index's 95%
threshold, and the Monte Carlo spread of an endpoint from 200 resamples (for the check's standard error).
Also the spread of the GPD shape fitted to Student t(4) losses at the 95% threshold (for a behavioural check).

Run with the sandbox interpreter; it takes a few minutes.
"""
import numpy as np
from scipy import stats

from b5_8_figures import Q50Y, gpd_fit, index_losses, pot_var

x = index_losses()
n = len(x)
u = np.quantile(x, 0.95)
y = (x[x > u] - u).to_numpy()


def boot(n_boot, rng):
    out = np.empty(n_boot)
    for b in range(n_boot):
        f = gpd_fit(y[rng.integers(0, len(y), len(y))])
        out[b] = pot_var(u, f["xi"], f["sigma"], n, len(y), Q50Y)
    return out


big = boot(20_000, np.random.default_rng(20261244))
print("reference 90% endpoints", np.quantile(big, [0.05, 0.95]))
small = np.array([np.quantile(boot(200, np.random.default_rng(seed)), [0.05, 0.95]) for seed in range(100)])
print("200-resample endpoints: mean", small.mean(axis=0), "sd", small.std(axis=0, ddof=1))

xis, vars_ = [], []
for seed in range(200):
    t = stats.t.rvs(4, size=20_000, random_state=np.random.default_rng(5000 + seed)) * 0.01
    uu = np.quantile(t, 0.95)
    f = gpd_fit(t[t > uu] - uu)
    xis.append(f["xi"])
    vars_.append(pot_var(uu, f["xi"], f["sigma"], len(t), int((t > uu).sum()), 0.999))
print("t4 at 95%: xi mean", np.mean(xis), "sd", np.std(xis, ddof=1), "| VaR 99.9 mean", np.mean(vars_), "sd", np.std(vars_, ddof=1),
      "true", stats.t.ppf(0.999, 4) * 0.01)
