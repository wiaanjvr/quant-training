# Parts 1 and 2 (reference): the engine, the record, the scenarios and the sensitivities.
import numpy as np
import pandas as pd


def _holdings(positions, prices, fx_rates, base):
    """Each holding's daily return in the base currency, its value today, and its currency."""
    held = positions.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()
    tickers = list(held["ticker"])
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    closes = closes.sort_index()[tickers]
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0).reindex(closes.index)
    levels = (closes * in_base[list(held["currency"])].to_numpy()).dropna()
    values = levels.iloc[-1] * held.set_index("ticker")["quantity"]
    return levels.pct_change().iloc[1:], values, held.set_index("ticker")["currency"]


def portfolio_returns(positions, prices, fx_rates, base):
    """Today's weights held constant: the daily portfolio return, the weights and the total value."""
    assets, values, _ = _holdings(positions, prices, fx_rates, base)
    weights = values / values.sum()
    return assets @ weights, weights, float(values.sum())


def ewma_volatility(returns, lam=0.94):
    """The firm's EWMA volatility, annualised: seeded with the first squared return, no mean, adjust=False."""
    return np.sqrt(252 * returns.pow(2).ewm(alpha=1 - lam, adjust=False).mean())


def historical_var(returns, confidence):
    return float(-np.quantile(np.asarray(returns, dtype=float), 1 - confidence))


def expected_shortfall(returns, confidence):
    r = np.asarray(returns, dtype=float)
    return float(-r[r <= np.quantile(r, 1 - confidence)].mean())


def max_drawdown(returns):
    """The deepest fall of the growth of 1, which starts at 1 before the first return."""
    growth = np.cumprod(np.r_[1.0, 1 + np.asarray(returns, dtype=float)])
    return float(np.min(growth / np.maximum.accumulate(growth) - 1))


def risk_pack(positions, prices, fx_rates, base):
    """The weekly figures for one client, in its base currency, today's weights over every return."""
    assets, values, currency = _holdings(positions, prices, fx_rates, base)
    w = values / values.sum()
    r = assets @ w
    growth = np.cumprod(np.r_[1.0, 1 + r.to_numpy()])
    month = growth[21:] / growth[:-21] - 1             # overlapping compounded 21-day returns
    cov = assets.cov()
    return {
        "value": float(values.sum()), "returns_used": int(len(r)), "volatility": float(r.std() * np.sqrt(252)),
        "ewma_volatility": float(ewma_volatility(r).iloc[-1]), "var_99": historical_var(r, 0.99),
        "es_99": expected_shortfall(r, 0.99), "var_95_month": historical_var(month, 0.95), "max_drawdown": max_drawdown(r),
        "hhi": float((w ** 2).sum()), "top5_share": float(w.nlargest(5).sum()),
        "currency_exposure": {c: float(v) for c, v in w.groupby(currency).sum().items()},
        "contributions": w * (cov @ w) / float(w @ cov @ w),
    }


# Part 2: the record, scenarios and sensitivities.
from numpy.lib.stride_tricks import sliding_window_view
from scipy import stats

LIBRARY = {"bear": ("2023-11-08", "2026-02-10"), "high_volatility": ("2024-03-25", "2024-09-25"),
           "regime_change": ("2025-05-15", "2026-07-16"), "rate_shock": ("2024-08-21", "2025-01-08"),
           "liquidity_crisis": ("2024-10-30", "2024-12-23")}


def _term(count, probability):
    return count * np.log(probability) if count > 0 else 0.0


def var_backtest(returns, confidence=0.99, window=250):
    """Historical VaR forecast for each day from the `window` returns before it; exceedances and the two tests."""
    x = returns.to_numpy(dtype=float)
    forecasts = -np.quantile(sliding_window_view(x[:-1], window), 1 - confidence, axis=1)
    outcome = x[window:]
    flags = outcome < -forecasts
    n, k, p = len(flags), int(flags.sum()), 1 - confidence
    phat = k / n
    pof = -2 * ((_term(n - k, 1 - p) + _term(k, p)) - (_term(n - k, 1 - phat) + _term(k, phat)))
    a, b = flags[:-1], flags[1:]
    n00, n01, n10, n11 = (int((~a & ~b).sum()), int((~a & b).sum()), int((a & ~b).sum()), int((a & b).sum()))
    pi = (n01 + n11) / (n - 1)
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ind = -2 * ((_term(n00 + n10, 1 - pi) + _term(n01 + n11, pi))
                - (_term(n00, 1 - pi01) + _term(n01, pi01) + _term(n10, 1 - pi11) + _term(n11, pi11)))
    return {"forecasts": pd.Series(forecasts, index=returns.index[window:]), "exceedances": k,
            "kupiec_p": float(stats.chi2.sf(pof, 1)), "independence_p": float(stats.chi2.sf(ind, 1))}


def _replay_weights(positions, prices, fx_rates, base):
    _, values, currency = _holdings(positions, prices, fx_rates, base)
    return values / values.sum(), currency


def scenario_pack(positions, prices, fx_rates, base, histories):
    """Each library window replayed on today's holdings (the C6 sheet, section 14), as a fraction of value."""
    w, currency = _replay_weights(positions, prices, fx_rates, base)
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    out = {}
    for name, history in histories.items():
        start, end = (pd.Timestamp(d) for d in LIBRARY[name])
        closes = history.pivot(index="date", columns="ticker", values="close")
        closes.index = pd.to_datetime(closes.index)
        m = closes.loc[end, w.index] / closes.loc[start, w.index] - 1
        x = (in_base.loc[end] / in_base.loc[start] - 1)[currency[w.index]].to_numpy()
        out[name] = float((w * ((1 + m) * (1 + x) - 1)).sum())
    return out


def _betas(positions, prices, market):
    closes = prices.pivot(index="date", columns="ticker", values="close")
    closes.index = pd.to_datetime(closes.index)
    tickers = sorted(set(positions["ticker"]))
    local = closes.sort_index()[tickers].pct_change()
    return pd.Series({t: pd.concat([local[t], market], axis=1).dropna().cov().iloc[0, 1]
                      / pd.concat([local[t], market], axis=1).dropna().iloc[:, 1].var() for t in tickers})


def sensitivities(positions, prices, fx_rates, base, market):
    """P&L fraction per +1% of the market (through betas) and per +1% of each foreign currency against the base."""
    w, currency = _replay_weights(positions, prices, fx_rates, base)
    beta = _betas(positions, prices, market)
    foreign = w.groupby(currency).sum().drop(base, errors="ignore")
    return {"market": float((w * beta[w.index]).sum() * 0.01), "currencies": {c: float(v * 0.01) for c, v in foreign.items()}}


def hypothetical(positions, prices, fx_rates, base, market, market_move, currency_moves):
    """A designed scenario repriced: each share by beta times the market move, compounded with its currency's move."""
    w, currency = _replay_weights(positions, prices, fx_rates, base)
    beta = _betas(positions, prices, market)
    x = currency[w.index].map(currency_moves).fillna(0.0)
    return float((w * ((1 + beta[w.index] * market_move) * (1 + x) - 1)).sum())


# Part 3: the weekly pack for every client.
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PACK_KEYS = ("value", "returns_used", "volatility", "ewma_volatility", "var_99", "es_99", "var_95_month", "max_drawdown",
             "hhi", "top5_share", "currency_exposure", "contributions")


def check_pack(pack):
    """Refuse a pack that cannot be right: every assertion names what it found."""
    missing = [k for k in PACK_KEYS if k not in pack]
    assert not missing, f"the pack is missing {missing}"
    numbers = {k: pack[k] for k in PACK_KEYS if k not in ("currency_exposure", "contributions")}
    bad = [k for k, v in numbers.items() if not np.isfinite(float(v))]
    assert not bad, f"not a number: {bad}"
    assert all(np.isfinite(float(v)) for v in dict(pack["currency_exposure"]).values()), "a currency exposure is not a number"
    assert all(np.isfinite(float(v)) for v in dict(pack["contributions"]).values()), "a contribution is not a number"
    assert pack["es_99"] >= pack["var_99"], f"ES {pack['es_99']:.4f} is below VaR {pack['var_99']:.4f}"
    assert -1.0 <= pack["max_drawdown"] <= 0.0, f"a drawdown of {pack['max_drawdown']:.4f} is impossible"
    total = float(pd.Series(pack["contributions"]).sum())
    assert abs(total - 1.0) < 1e-9, f"contributions add up to {total:.12f}, not 1"
    assert pack["volatility"] > 0, f"volatility {pack['volatility']} is not positive"


def pack_all(holdings, accounts, clients, prices, fx_rates, histories):
    """One row per client with holdings, in its own base currency."""
    rows = holdings.merge(accounts, on="account_id").merge(clients[["client_id", "base_currency"]], on="client_id")
    table = {}
    for client, group in rows.groupby("client_id"):
        base = group["base_currency"].iloc[0]
        positions = group[["ticker", "quantity", "currency"]]
        mine = prices[prices["ticker"].isin(positions["ticker"])]          # pivot only the client's shares
        pack = risk_pack(positions, mine, fx_rates, base)
        check_pack(pack)
        returns, _, _ = portfolio_returns(positions, mine, fx_rates, base)
        scenarios = scenario_pack(positions, mine, fx_rates, base,
                                  {n: h[h["ticker"].isin(positions["ticker"])] for n, h in histories.items()})
        worst = min(scenarios, key=scenarios.get)
        table[client] = {"value": pack["value"], "volatility": pack["volatility"], "var_99": pack["var_99"],
                         "es_99": pack["es_99"], "max_drawdown": pack["max_drawdown"], "hhi": pack["hhi"],
                         "worst_scenario": worst, "worst_scenario_pnl": scenarios[worst],
                         "exceedances": var_backtest(returns)["exceedances"]}
    return pd.DataFrame.from_dict(table, orient="index")


def dashboard(table):
    """Three panels for the risk committee: VaR and ES by client, the worst scenario, and concentration."""
    fig = make_subplots(rows=3, cols=1, subplot_titles=("1-day 99% VaR and ES (historical, % of value)",
                                                         "Worst crisis-library replay (% of value)",
                                                         "Concentration: Herfindahl index"))
    names = list(table.index)
    fig.add_trace(go.Bar(x=names, y=100 * table["var_99"], name="VaR 99%"), row=1, col=1)
    fig.add_trace(go.Bar(x=names, y=100 * table["es_99"], name="ES 99%"), row=1, col=1)
    fig.add_trace(go.Bar(x=names, y=100 * table["worst_scenario_pnl"], name="worst replay",
                         hovertext=table["worst_scenario"]), row=2, col=1)
    fig.add_trace(go.Bar(x=names, y=table["hhi"], name="HHI"), row=3, col=1)
    fig.update_yaxes(title_text="% of value", row=1, col=1)
    fig.update_yaxes(title_text="% of value", row=2, col=1)
    fig.update_yaxes(title_text="HHI", row=3, col=1)
    fig.update_xaxes(title_text="client", row=3, col=1)
    fig.update_layout(title="Weekly risk pack", height=900, barmode="group")
    return fig


holdings = pd.read_csv("holdings.csv")
accounts = pd.read_csv("accounts.csv")
clients = pd.read_csv("clients.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
histories = {name: pd.read_parquet(f"{name}_prices.parquet") for name in LIBRARY}
table = pack_all(holdings, accounts, clients, prices, fx_rates, histories)
fig = dashboard(table)

base = clients.set_index("client_id")["base_currency"]
usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0).iloc[-1]
total_usd = float((table["value"] * base[table.index].map(usd)).sum())
riskiest = table["var_99"].idxmax()
failing = table[table["exceedances"] > 10].index.tolist()
report = f"""# Weekly risk pack, 30 October 2026

## Summary
{len(table)} client portfolios, USD {total_usd:,.0f} in shares at today's rates, each measured in its own base currency
on every daily return since 2 November 2023, with today's holdings held constant. The largest 1-day 99% historical VaR is
{table.loc[riskiest, 'var_99']:.2%} of value ({riskiest}); the median is {table['var_99'].median():.2%}.

## Exceptions
Clients whose 99% VaR was exceeded on more than 10 of the last 532 days (5.3 expected): {', '.join(failing) or 'none'}.
The worst replay in the crisis library is {table['worst_scenario_pnl'].min():.1%} of value
({table['worst_scenario_pnl'].idxmin()}, {table.loc[table['worst_scenario_pnl'].idxmin(), 'worst_scenario']}).

## Limitations
VaR and ES are historical, 1-day, at 99%, on one three-year window: not worst cases, and blind to anything worse than
the window held. The pack covers the shares in holdings.csv only: no cash, bonds or funds, no liquidity, no costs. The
replays are synthetic histories, not forecasts, and every figure assumes today's holdings were held throughout.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(table.round(4).to_string())
print(report)
