import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qcheck import chart_title, check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
CURVES = pd.read_csv("yield_curves.csv", parse_dates=["date"])
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
MODELS = {"cautious": ({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}, "2023-11-01"),
          "income": ({"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05}, "2026-02-02"),
          "balanced": ({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01"),
          "growth": ({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}, "2023-11-01"),
          "flagship": ({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}, "2023-11-01")}
KEYS = ["total_return", "annual_return", "volatility", "sharpe", "sharpe_low", "sharpe_high", "sortino",
        "tracking_error", "information_ratio", "max_drawdown", "contributions"]
_rate = {(d, c): v for d, c, v in zip(FX["date"], FX["currency"], FX["usd_per_unit"])}
_months = set(pd.Series(NAV.index, index=NAV.index).groupby([NAV.index.year, NAV.index.month]).max())
INTERVAL = ((-0.84525, 0.02623), (0.95444, 0.02678))      # the flagship in dollars, as part 2


def reference(model, base):
    """Money per fund in the base currency, day by day; every statistic written out."""
    targets, launch = MODELS[model]
    dates = [d for d in NAV.index if d >= pd.Timestamp(launch)]

    def dollar(d):
        return 1.0 if base == "USD" else 1.0 / _rate[(d, base)]

    money = dict(targets)
    gains = {f: 0.0 for f in targets}
    returns, bench = [], []
    for prev, d in zip(dates[:-1], dates[1:]):
        before = sum(money.values())
        for f in money:
            r = NAV.at[d, f] / NAV.at[prev, f] * dollar(d) / dollar(prev) - 1
            gains[f] += money[f] * r
            money[f] *= 1 + r
        after = sum(money.values())
        returns.append(after / before - 1)
        bench.append(INDEX[d] / INDEX[prev] * dollar(d) / dollar(prev) - 1)
        if d in _months:
            money = {f: after * w for f, w in targets.items()}
    rf_rows = CURVES[(CURVES["currency"] == base) & (CURVES["tenor"] == "3M")].set_index("date")["yield"]
    rf = [rf_rows[d] / 252 for d in dates[1:]]
    n = len(returns)
    e = [r - f for r, f in zip(returns, rf)]
    a = [r - b for r, b in zip(returns, bench)]

    def mean(x):
        return sum(x) / len(x)

    def sd(x):
        m = mean(x)
        return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))

    total = math.prod(1 + r for r in returns) - 1
    level, peak, worst = 1.0, 1.0, 0.0
    for r in returns:
        level *= 1 + r
        peak = max(peak, level)
        worst = min(worst, level / peak - 1)
    return {"total_return": total, "annual_return": (1 + total) ** (252 / n) - 1, "volatility": sd(returns) * math.sqrt(252),
            "sharpe": mean(e) / sd(e) * math.sqrt(252),
            "sortino": mean(e) / math.sqrt(sum(min(v, 0.0) ** 2 for v in e) / n) * math.sqrt(252),
            "tracking_error": sd(a) * math.sqrt(252), "information_ratio": mean(a) / sd(a) * math.sqrt(252),
            "max_drawdown": worst, "contributions": gains, "n": n}


FLAG_USD, CAUTIOUS_ZAR = reference("flagship", "USD"), reference("cautious", "ZAR")


def pack(s, model, base, seed=20261270):
    got = s.call("analytics_pack", model, base, NAV, FX, CURVES, INDEX, rng=np.random.default_rng(seed))
    expect.true(isinstance(got, dict) and set(got) == set(KEYS),
                f'`analytics_pack("{model}", "{base}", ...)` should return a dict with exactly the keys {KEYS}, but it returned {short(got)}.')
    return got


def agree(s, model, base, ref, keys):
    got = pack(s, model, base)
    for key in keys:
        if key == "contributions":
            for fund, value in ref["contributions"].items():
                expect.close(got["contributions"].get(fund), value, kind="numerical", what=f'analytics_pack("{model}", "{base}", ...)["contributions"]["{fund}"]')
        else:
            expect.close(got[key], ref[key], kind="numerical", what=f'analytics_pack("{model}", "{base}", ...)["{key}"]')


@check("The flagship in dollars: returns and risk", concept="port.contribution",
       feedback="Invested at the close of 1 November 2023, earning from the next day, drifting and rebalanced at month "
       "ends; the compound return, its annualised form (252 / n), the sample volatility, the drawdown and contributions.")
def flagship_returns(s):
    agree(s, "flagship", "USD", FLAG_USD, ["total_return", "annual_return", "volatility", "max_drawdown", "contributions"])


@check("The flagship in dollars: the ratios", concept="port.information_ratio",
       feedback="Sharpe and Sortino against the USD 3M yield over 252 on the same day; tracking error and information "
       "ratio against the index's daily return.")
def flagship_ratios(s):
    agree(s, "flagship", "USD", FLAG_USD, ["sharpe", "sortino", "tracking_error", "information_ratio"])


@check("The cautious model in rand", concept="port.sharpe",
       feedback="Everything in the client's currency: the funds' returns and the index's compounded with the rand price of "
       "a dollar, and the risk-free rate the ZAR 3M yield over 252.")
def cautious_rand(s):
    agree(s, "cautious", "ZAR", CAUTIOUS_ZAR, ["total_return", "volatility", "sharpe", "sortino", "tracking_error",
                                               "information_ratio", "max_drawdown", "contributions"])


@check("The Sharpe interval comes from the rng", category="numerical", concept="stat.bootstrap_ci",
       feedback="The pack's interval is part 2's: blocks of 21 days, 2,000 resamples, a 90% level, drawn only from the "
       "rng passed in.")
def interval(s):
    got = pack(s, "flagship", "USD", seed=20261271)
    expect.estimate(got["sharpe_low"], INTERVAL[0][0], INTERVAL[0][1] * 1.05, what='analytics_pack("flagship", "USD", ...)["sharpe_low"]')
    expect.estimate(got["sharpe_high"], INTERVAL[1][0], INTERVAL[1][1] * 1.05, what='analytics_pack("flagship", "USD", ...)["sharpe_high"]')
    again = pack(s, "flagship", "USD", seed=20261271)
    expect.true(again["sharpe_low"] == got["sharpe_low"], "The same seed gave a different interval: draw only from the `rng` argument.")


@check("Four titled panels", concept="ds.subplots",
       feedback="Return a matplotlib figure with four axes: the growth of 1 against the index, the drawdown, the rolling "
       "volatility and the contributions, each with a title.")
def chart(s):
    fig = s.call("pack_chart", "cautious", "ZAR", NAV, FX, CURVES, INDEX)
    expect.true(isinstance(fig, plt.Figure), f"`pack_chart(...)` should return a matplotlib Figure, but it returned {short(fig)}.")
    panels = {}
    for ax in fig.axes:
        spec = ax.get_subplotspec()
        key = spec.get_geometry() if spec is not None else id(ax)
        panels.setdefault(key, []).append(ax)
    with_data = {k: axes for k, axes in panels.items() if any(ax.has_data() for ax in axes)}
    expect.true(len(with_data) == 4, f"`pack_chart(...)` should have four panels with data, but it has {len(with_data)}.")
    expect.true(all(any(chart_title(ax).strip() for ax in axes) for axes in with_data.values()),
                "Every panel of `pack_chart(...)` needs a title.")


@check("Nothing passed in is changed", category="quality", concept="port.twr",
       feedback="Select and convert into new tables; never add columns to the caller's NAVs or sort the curves in place.")
def no_mutation(s):
    s.expect_no_mutation("analytics_pack", "growth", "GBP", NAV.copy(), FX.copy(), CURVES.copy(), INDEX.copy(),
                         np.random.default_rng(3))


@check("Hidden check", hidden=True, category="edge", concept="port.contribution",
       feedback="A hidden check asks for the income model, launched on 2 February 2026. Its record starts the next "
       "business day: nothing before its launch belongs in its returns, its annualisation or its drawdown.")
def income(s):
    agree(s, "income", "GBP", reference("income", "GBP"), ["total_return", "annual_return", "max_drawdown", "contributions"])


@check("Hidden check", hidden=True, category="correctness", concept="fin.fx_return",
       feedback="A hidden check asks for another model in euros. The index must be converted to the client's currency too: "
       "an active return compares two returns in the same currency.")
def balanced_euro(s):
    agree(s, "balanced", "EUR", reference("balanced", "EUR"), ["tracking_error", "information_ratio"])
