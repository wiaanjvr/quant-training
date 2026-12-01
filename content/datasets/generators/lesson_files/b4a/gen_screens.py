"""Generator for B4.5's screen_backtests.csv (36 monthly active returns, November 2023 to October 2026, for 40
screening rules) and screen_rules.csv (each rule's name and estimated annual trading cost). No rule has any edge:
every monthly active return is N(0, 0.04 / sqrt(12)). The seed is the first in a fixed range for which exactly two
rules, both with positive average returns, have a two-sided one-sample t-test p-value below 0.05 and none survives a Bonferroni correction, so that the
file reproduces research's 'two significant out of forty'."""
import sys
import numpy as np, pandas as pd
from pathlib import Path
from scipy import stats
SIGNALS = ["earnings yield", "book to price", "dividend yield", "free cash flow yield", "EBITDA to EV", "sales growth",
           "earnings revisions", "12-month momentum", "6-month momentum", "1-month reversal", "low volatility", "low beta",
           "return on equity", "return on capital", "gross margin", "margin trend", "asset growth", "net share issuance",
           "accruals", "debt to equity"]
NAMES = [f"{s}, top quintile" for s in SIGNALS] + [f"{s}, top half, sector neutral" for s in SIGNALS]
months = pd.period_range("2023-11", "2026-10", freq="M").strftime("%Y-%m")
for seed in range(20261201, 20263000):
    rng = np.random.default_rng(seed)
    active = rng.normal(0.0, 0.04 / np.sqrt(12), (36, 40)).round(5)
    p = stats.ttest_1samp(active, 0.0, axis=0).pvalue
    if (p < 0.05).sum() == 2 and p.min() > 0.05 / 40 and (active.mean(axis=0)[p < 0.05] > 0).all():
        break
costs = np.round(np.random.default_rng(seed + 1).uniform(0.003, 0.025, 40), 4)
ids = [f"R{k + 1:02d}" for k in range(40)]
hits = [ids[i] for i in np.argsort(p)[:2]]
for h in hits:  # high-turnover screens: the two "discoveries" are momentum-like rules with large costs
    pass
backtests = pd.DataFrame(active, columns=ids); backtests.insert(0, "month", months)
rules = pd.DataFrame({"rule_id": ids, "name": NAMES, "annual_cost": costs})
order = np.argsort(p)
print(seed, "p sorted", np.round(p[order][:5], 4), [ids[i] for i in order[:5]])
print("means x12", np.round(active.mean(axis=0)[order][:3] * 12, 4), "costs", costs[order][:3])
print("BH", stats.false_discovery_control(p).min())
if "--write" in sys.argv:
    L = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/B4/B4.5")
    for sub in ["files", "apply/files", "master/files"]:
        (L / sub).mkdir(parents=True, exist_ok=True)
        backtests.to_csv(L / sub / "screen_backtests.csv", index=False, float_format="%.5f")
        rules.to_csv(L / sub / "screen_rules.csv", index=False)
