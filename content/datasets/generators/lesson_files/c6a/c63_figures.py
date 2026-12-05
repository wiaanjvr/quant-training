"""C6.3 (Historical and parametric VaR): every figure the lesson quotes.

The firm's largest client, the Chen-Whitfield Family (C022, USD base, USD and GBP accounts): holdings at the close of
2026-10-30 (holdings.csv), each holding's base-currency daily simple return (C4 section 3: price x usd_per_unit of the
listing currency / usd_per_unit of the base currency), today's weights held constant (c6_definitions.md section 3),
VaR by sections 3 and 4. Run with the sandbox interpreter.
"""
import numpy as np
import pandas as pd
from scipy import stats

D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/"


def load():
    prices = pd.read_csv(D + "prices.csv", parse_dates=["date"])
    fx = pd.read_csv(D + "fx_rates.csv", parse_dates=["date"])
    holdings = pd.read_csv(D + "holdings.csv")
    accounts = pd.read_csv(D + "accounts.csv")
    clients = pd.read_csv(D + "clients.csv")
    return prices, fx, holdings.merge(accounts, on="account_id"), clients


def client_positions(holdings, client):
    h = holdings[holdings.client_id == client]
    return h.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()


def base_returns(positions, prices, fx, base):
    closes = prices.pivot(index="date", columns="ticker", values="close")[positions.ticker]
    usd = fx.pivot(index="date", columns="currency", values="usd_per_unit")
    usd["USD"] = 1.0
    local = closes.mul(usd[positions.currency].to_numpy() if False else 1.0)
    conv = pd.DataFrame({t: closes[t] * usd[c] / usd[base] for t, c in zip(positions.ticker, positions.currency)})
    value = conv.iloc[-1] * positions.set_index("ticker")["quantity"]
    return conv.pct_change().iloc[1:].dropna(), value


def var_figures(r, w, value_total, label):
    rp = r @ w
    n = len(rp)
    out = {}
    for c in (0.95, 0.99):
        a = 1 - c
        hist = -np.quantile(rp, a)
        sd = rp.std(ddof=1)
        par = stats.norm.ppf(c) * sd
        par_mean = par - rp.mean()
        es = -rp[rp <= np.quantile(rp, a)].mean()
        out[c] = (hist, par, par_mean, es)
        print(f"{label} 1-day {c:.0%}: hist {hist:.4%} ({hist * value_total:,.0f}) param {par:.4%} ({par * value_total:,.0f})"
              f" with mean {par_mean:.4%}; ES hist {es:.4%}; n {n}")
    h = 21
    rh = (1 + rp).rolling(h).apply(np.prod, raw=True).dropna() - 1
    for c in (0.95, 0.99):
        a = 1 - c
        direct = -np.quantile(rh, a)
        scaled = np.sqrt(h) * -np.quantile(rp, a)
        par = stats.norm.ppf(c) * rp.std(ddof=1) * np.sqrt(h)
        par_mean = par - rp.mean() * h
        print(f"{label} 21-day {c:.0%}: direct {direct:.4%} ({direct * value_total:,.0f}), scaled hist {scaled:.4%}, param "
              f"{par:.4%} ({par * value_total:,.0f}), param with mean {par_mean:.4%}; overlapping n {len(rh)}")
    print(f"{label} worst day {rp.min():.4%} on {rp.idxmin().date()}, worst 21-day {rh.min():.4%} ending {rh.idxmin().date()}")
    print(f"{label} excess kurtosis {stats.kurtosis(rp):.2f}, skew {stats.skew(rp):.2f}, annual vol {rp.std() * np.sqrt(252):.2%}")
    return rp


def main():
    prices, fx, holdings, clients = load()
    for client in ["C022", "C023", "C004", "C014"]:
        pos = client_positions(holdings, client)
        base = clients.set_index("client_id").loc[client, "base_currency"]
        r, value = base_returns(pos, prices, fx, base)
        w = (value / value.sum()).reindex(r.columns)
        print(f"== {client} {clients.set_index('client_id').loc[client, 'name']}, base {base}, {len(pos)} holdings, "
              f"value {value.sum():,.2f}; currencies {sorted(set(pos.currency))}")
        rp = var_figures(r, w, value.sum(), client)
        last = rp.iloc[-261:]
        print(f"{client} last 261 days 1-day 99% hist {-np.quantile(last, 0.01):.4%} param {stats.norm.ppf(0.99) * last.std():.4%}")
        if client == "C022":
            top = (w.sort_values(ascending=False)).head(5)
            print("top weights", top.round(4).to_dict())
            print("weights GBP share", round(float(w[pos.set_index('ticker').currency.reindex(w.index) == 'GBP'].sum()), 4))
            # count of days beyond parametric 99% in sample
            sd = rp.std()
            print("days below -z99 sd:", int((rp < -stats.norm.ppf(0.99) * sd).sum()), "expected", round(0.01 * len(rp), 1))
            print("days below -z95 sd:", int((rp < -stats.norm.ppf(0.95) * sd).sum()), "expected", round(0.05 * len(rp), 1))
            # regimes
            reg = pd.read_csv(D + "regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(rp.index)
            for g in ["calm", "bull", "bear", "high_volatility"]:
                x = rp[reg == g]
                print("  regime", g, len(x), f"hist99 {-np.quantile(x, 0.01):.4%}")


if __name__ == "__main__":
    main()
