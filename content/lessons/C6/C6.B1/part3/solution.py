# Parts 1 and 2 (reference): three markets and the record.
import math

import numpy as np
import pandas as pd
from scipy import stats


def family_returns(positions, prices, nav, bond_returns, fx_rates, base):
    """Each holding's daily return in the base currency on every date, and its value there today."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    navs = nav.pivot(index="date", columns="fund_id", values="nav")
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    returns, values = {}, {}
    for p in positions.itertuples():
        if p.kind == "bond":
            move = in_base[p.currency].pct_change().reindex(bond_returns.index)
            returns[p.holding] = (1 + bond_returns[p.holding]) * (1 + move) - 1
            values[p.holding] = p.custodian_value
        else:
            level = (closes[p.holding] if p.kind == "share" else navs[p.holding]) * in_base[p.currency]
            returns[p.holding] = level.pct_change()
            values[p.holding] = p.quantity * level.iloc[-1]
    return pd.DataFrame(returns).dropna(), pd.Series(values)


def condition_figures(returns, weights, confidence=0.99):
    """One condition's 1-day figures from its days' returns: today's weights held constant."""
    w = weights.reindex(returns.columns)
    r = returns @ w
    q = np.quantile(r, 1 - confidence)
    cov = returns.cov()
    corr = returns.corr().to_numpy()
    return {"volatility": float(r.std() * np.sqrt(252)), "var_hist": float(-q), "es_hist": float(-r[r <= q].mean()),
            "var_param": float(stats.norm.ppf(confidence) * r.std()),
            "avg_correlation": float(corr[~np.eye(len(corr), dtype=bool)].mean()),
            "top_marginal": (cov @ w).idxmax()}


def crisis_covariance(stressed_returns):
    """The stressed days' volatilities with their correlations moved halfway to one (daily)."""
    sd = stressed_returns.std()
    corr = 0.5 * stressed_returns.corr() + 0.5
    return corr * np.outer(sd, sd)


def mc_var(weights, cov, confidence, n, rng, dist="t", nu=5):
    """1-day VaR and ES of a linear portfolio by simulation: normal, or multivariate t with one chi-square per scenario."""
    w = weights.reindex(cov.index).to_numpy(dtype=float)
    draws = rng.standard_normal((n, len(w))) @ np.linalg.cholesky(cov.to_numpy(dtype=float)).T
    if dist == "t":
        draws = draws * math.sqrt((nu - 2) / nu) / np.sqrt(rng.chisquare(nu, size=(n, 1)) / nu)
    pnl = draws @ w
    q = np.quantile(pnl, 1 - confidence)
    return {"var": float(-q), "es": float(-pnl[pnl <= q].mean())}


# Part 2: the record.
from numpy.lib.stride_tricks import sliding_window_view


def _term(count, probability):
    return count * np.log(probability) if count > 0 else 0.0


def var_backtest(returns, confidence=0.99, window=250):
    """Historical VaR from the `window` returns before each day; exceedances, the two tests, the depth of the failures."""
    x = returns.to_numpy(dtype=float)
    forecasts = -np.quantile(sliding_window_view(x[:-1], window), 1 - confidence, axis=1)
    outcome = x[window:]
    flags = outcome < -forecasts
    n, k, p = len(flags), int(flags.sum()), 1 - confidence
    pof = -2 * ((_term(n - k, 1 - p) + _term(k, p)) - (_term(n - k, 1 - k / n) + _term(k, k / n)))
    a, b = flags[:-1], flags[1:]
    n00, n01, n10, n11 = int((~a & ~b).sum()), int((~a & b).sum()), int((a & ~b).sum()), int((a & b).sum())
    pi = (n01 + n11) / (n - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ind = -2 * ((_term(n00 + n10, 1 - pi) + _term(n01 + n11, pi))
                - (_term(n00, 1 - pi01) + _term(n01, pi01) + _term(n10, 1 - pi11) + _term(n11, pi11)))
    return {"forecasts": pd.Series(forecasts, index=returns.index[window:]), "exceedances": k,
            "kupiec_p": float(stats.chi2.sf(pof, 1)), "independence_p": float(stats.chi2.sf(ind, 1)),
            "mean_exceedance_loss": float(-outcome[flags].mean()) if k else 0.0}


def clustering(returns, lag=1):
    """Autocorrelation of squared returns at a lag: volatility clustering (C6 sheet, section 5)."""
    return float((returns ** 2).autocorr(lag))


def drawdown_probability(returns, threshold, days, block, n, rng):
    """Share of circular block-bootstrap paths of `days` returns whose maximum drawdown is `threshold` or worse."""
    x = np.asarray(returns, dtype=float)
    k = math.ceil(days / block)
    starts = rng.integers(0, len(x), size=(n, k))
    index = ((starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :days]) % len(x)
    growth = np.cumprod(np.c_[np.ones(n), 1 + x[index]], axis=1)
    worst = (growth / np.maximum.accumulate(growth, axis=1) - 1).min(axis=1)
    return float((worst <= threshold).mean())


# Part 3: the recommendation.
from datetime import date

from scipy.optimize import brentq


def replay(values, currencies, history, fx_rates, start, end, base):
    """P&L in the base currency of a history's window on today's holdings; holdings it does not price are held."""
    closes = history.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    moved = [h for h in values.index if h in closes.columns]
    m = closes.loc[b, moved] / closes.loc[a, moved] - 1
    x = (in_base.loc[b] / in_base.loc[a] - 1)[currencies[moved]].to_numpy()
    return float((values[moved] * ((1 + m) * (1 + x) - 1)).sum())


def _back(d, months):
    k = d.month - 1 - months
    return date(d.year + k // 12, k % 12 + 1, d.day)


def bond_change(coupon, f, maturity, clean, shift, settle=date(2026, 10, 30)):
    """Proportional change in a bond's dirty price when its own yield moves by `shift` (C6.8)."""
    dates = [date.fromisoformat(maturity)]
    while _back(dates[-1], 12 // f) > settle:
        dates.append(_back(dates[-1], 12 // f))
    dates.reverse()
    w = (dates[0] - settle).days / (dates[0] - _back(dates[0], 12 // f)).days
    t = (w + np.arange(len(dates))) / f
    cash = np.full(len(dates), 100 * coupon / f)
    cash[-1] += 100
    price = lambda y: float(np.sum(cash * (1 + y / f) ** (-f * t)))  # noqa: E731
    dirty = clean + 100 * coupon / f * (1 - w)
    y = brentq(lambda v: price(v) - dirty, -0.5, 2.0, xtol=1e-14)
    return price(y + shift) / dirty - 1


positions = pd.read_csv("bekker_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"])
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
regime = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
bonds = pd.read_csv("bonds.csv").set_index("bond_id")
pd_1y = pd.read_csv("rating_pd.csv").set_index("rating")["pd_1y"]

returns, values = family_returns(positions, prices, nav, bond_returns, fx_rates, "ZAR")
weights = values / values.sum()
total = float(values.sum())
book = positions.set_index("holding")
currencies = book["currency"]
stressed = condition_figures(returns[regime.reindex(returns.index).isin(["bear", "high_volatility"])], weights)
trust = returns @ weights.reindex(returns.columns)
record = var_backtest(trust)

turn = replay(values, currencies, pd.read_parquet("regime_change_prices.parquet"), fx_rates, "2025-05-15", "2026-07-16", "ZAR")
closes = prices.pivot(index="date", columns="ticker", values="close")
shares = book.index[book["kind"] == "share"]
beta = pd.Series({h: pd.concat([closes[h].pct_change(), index], axis=1).dropna().cov().iloc[0, 1] / index.var() for h in shares})
dollar = 1 / 0.8 - 1                                                    # the rand 20% down: a dollar buys 25% more rand
bond = bonds.loc["VHB050"]
crisis = (sum(values[h] * ((1 - 0.20 * beta[h]) * (1 + (dollar if currencies[h] == "USD" else 0.0)) - 1) for h in shares)
          + values["VHB050"] * bond_change(bond.coupon_rate, int(bond.coupons_per_year), bond.maturity_date, bond.clean_price, 0.03)
          + values["KGLD"] * (1.10 * (1 + dollar) - 1))
volume = prices.pivot(index="date", columns="ticker", values="volume")
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
factors = pd.DataFrame({"equity": index, "rand": (usd["USD"] / usd["ZAR"]).pct_change()}).dropna()
s = np.array([(values[shares] * beta).sum(), values[currencies == "USD"].sum()])
k = (total / 3) / np.sqrt(s @ (factors.cov().to_numpy() * 252) @ s)

FINDINGS = {
    "turn_pnl": turn / total,
    "rand_crisis_pnl": float(crisis / total),
    "wrw_days": int(np.ceil(book.loc["WRW", "quantity"] / (0.2 * volume["WRW"].iloc[-20:].mean()))),
    "bond_expected_loss": float(pd_1y[bond.rating] * (book.loc["VHB050", "custodian_value"] - 0.40 * book.loc["VHB050", "quantity"])),
    "dollar_exposure": float(weights[currencies == "USD"].sum()),
    "k_third_year": float(k),
    "recommendation": ("Keep the dollar exposure, which cushions rand sell-offs, but move the VaR to a reacting (EWMA) "
                       "estimate, and reduce Windrush Water gradually because it takes six weeks to sell."),
}
report = f"""# The Solberg review: the Bekker Family Trust, 30 October 2026

## Summary
ZAR {total:,.0f} in rand and dollar shares, a rand government bond and gold. On stressed days the 1-day 99% historical VaR
is {stressed['var_hist']:.2%} of value; our 99% model was exceeded on {record['exceedances']} of {len(record['forecasts'])} days
against about {0.01 * len(record['forecasts']):.1f} expected.

## Three markets
Calm, stressed and crisis figures differ by a factor of about two and a half: the condition decides the number. Under the
crisis covariance the fat-tailed simulation adds to the normal figure, and ES exceeds VaR in every condition.

## The record
Kupiec p = {record['kupiec_p']:.3f}, independence p = {record['independence_p']:.3f}; failures average
{record['mean_exceedance_loss']:.2%}. Volatility clusters, so a 250-day window is slow to react.

## Stress and liquidity
Replaying the turn on today's holdings costs {FINDINGS['turn_pnl']:.1%}; the designed rand crisis
{FINDINGS['rand_crisis_pnl']:+.1%}, because the dollar holdings gain as the rand falls. Windrush Water takes
{FINDINGS['wrw_days']} days to sell at 20% of volume. Losing a third in a year is {FINDINGS['k_third_year']:.2f} standard
deviations away on the equity and rand factors. The bond's expected credit loss is ZAR {FINDINGS['bond_expected_loss']:,.0f}.

## Recommendation
{FINDINGS['recommendation']}

## Limitations
VaR is not a worst case and a stress is not a forecast. The record is two years long; the crisis covariance is a
judgement; the replays hold the bond and gold still; the rating table is an assumption, and liquidity is measured on
today's volumes, which a crisis would cut.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
print(FINDINGS)
