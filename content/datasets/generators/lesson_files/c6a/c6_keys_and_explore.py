"""C6.1 to C6.5: the numeric question keys, the figures quoted in explanations and drills, and every Explore insight,
recomputed. Each lesson's explore.py is run as shipped and with each experiment's change applied, in a temporary
folder holding the files it reads. Run with the sandbox interpreter; it prints, it writes nothing in the repository."""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content")
PY = sys.executable
FILES = {
    "C6.1": [ROOT / "datasets/v1/market/index.csv"],
    "C6.2": [ROOT / "lessons/C6/C6.2/files/model_values.csv"],
    "C6.3": [ROOT / f"datasets/v1/market/{f}" for f in ("prices.csv", "fx_rates.csv", "holdings.csv", "accounts.csv")],
    "C6.4": [ROOT / "lessons/C6/C6.4/files/kaltenbach_returns.csv", ROOT / "lessons/C6/C6.4/files/kaltenbach_positions.csv"],
    "C6.5": [ROOT / "datasets/v1/market/index.csv"],
}
VARIANTS = {
    "C6.1": [("lam = 0.94 ", "lam = 0.97 "), ("window = 63 ", "window = 21 "),
             (None, "centred = returns.rolling(21, center=True).std() * np.sqrt(252); print(round(centred['2025-10-10'], 4))"),
             (None, "print([round(returns.abs().autocorr(k), 4) for k in range(1, 6)])")],
    "C6.2": [('model = "growth"', 'model = "cautious"'), ("mu = None", "mu = 0.0"), ("years = 3", "years = 10"),
             (None, "print(round(1 / (1 + drawdown.min()) - 1, 4))")],
    "C6.3": [("confidence = 0.99", "confidence = 0.95"), ('start = "2023-11-02"', 'start = "2025-10-31"'),
             ("horizon = 1 ", "horizon = 21 "), (None, "print(int((portfolio < -parametric).sum()))")],
    "C6.4": [("seed = 20261212", "seed = 7"), ("n = 200_000", "n = 20_000"), ('dist = "normal"', 'dist = "t"'),
             (None, "sd = np.sqrt(np.diag(cov.to_numpy())); ind = np.sqrt(h) * rng.standard_normal((n, len(cov))) * sd; "
                    "print(round(-np.quantile(ind @ values.to_numpy(), 0.01)))")],
    "C6.5": [("confidence = 0.95", "confidence = 0.99"), ('model = "historical"', 'model = "ewma"'),
             ("p_default = 0.04", "p_default = 0.06"),
             (None, "q = np.quantile(r, 0.01); print(round(-r[r <= q].mean(), 6))")],
}


def run_explores():
    for lesson, variants in VARIANTS.items():
        source = (ROOT / f"lessons/C6/{lesson}/explore.py").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            for f in FILES[lesson]:
                shutil.copy(f, tmp)
            for old, new in [(None, None)] + variants:
                code = source if old is None and new is None else (source + "\n" + new if old is None else source.replace(old, new, 1))
                Path(tmp, "explore.py").write_text(code)
                out = subprocess.run([PY, "explore.py"], cwd=tmp, capture_output=True, text=True)
                print(f"== {lesson} {new or 'as shipped'}\n{out.stdout.strip()}{out.stderr.strip()}")


def keys():
    v = 0.94 * 0.12 ** 2 / 252 + 0.06 * 0.03 ** 2
    print("C6.1 q1", math.sqrt(252 * v), "mixed units", math.sqrt(0.94 * 0.0144 + 0.06 * 0.0009))
    print("C6.1 q2", 1 - 0.94 ** 11, "q4", 0.1059 / math.sqrt(124), "half-lives", math.log(0.5) / math.log(0.94),
          math.log(0.5) / math.log(0.97))
    x = np.array([100, 110, 99, 105, 112, 100])
    print("C6.2 q1", (x / np.maximum.accumulate(x) - 1).min(), "q6", 1 / 0.75 - 1)
    print("C6.3 q2", stats.norm.ppf(0.99) * 0.011 * 1e7, stats.norm.ppf(0.95) * 0.011 * 1e7, "q3", 0.02 * math.sqrt(10))
    print("C6.4 q6", stats.norm.cdf(-0.10 / 0.08), "q5 step at barrier, share of price", 0.25 / 1.035)
    print("C6.5 q2", stats.binom.sf(2, 12, 0.05), "4 in 12", stats.binom.sf(3, 12, 0.05), "q6",
          0.01 * stats.norm.pdf(stats.norm.ppf(0.99)) / 0.01, "ratios", stats.norm.pdf(stats.norm.ppf(0.99)) / 0.01 / stats.norm.ppf(0.99))
    print("C6.5 debrief: 2 exceedances in the first 6 months after the break", stats.binom.sf(1, 6, 0.05))
    a = 3e6 * 0.16 / math.sqrt(252)
    b = 2e6 * 0.06 / math.sqrt(252)
    z = stats.norm.ppf(0.99)
    print("drill c6_3", z * math.sqrt(a * a + b * b - 0.4 * a * b), z * math.sqrt(10 * (a * a + b * b - 0.4 * a * b)), "equity alone", z * a)
    print("drill c6_4 linear VaR", stats.norm.ppf(0.95) * 0.045 * 990_000, "floor", 0.04 * 1e6)


if __name__ == "__main__":
    keys()
    run_explores()
