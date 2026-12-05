"""C6.5 (Expected Shortfall and tail risk): every figure the lesson quotes.

Definitions: c6_definitions.md sections 3, 4, 7 and 9. The monthly story replays the firm's monthly VaR model (95%,
21-day normal with zero mean, sigma from the 250 daily returns ending at the previous month end) through the
regime_change environment's index; months are calendar months, last business day to last business day. The daily
backtests use the v1 index. Run with the sandbox interpreter.
"""
import numpy as np
import pandas as pd
from scipy import stats

V1 = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"


def monthly(levels):
    r = levels.pct_change()
    ends = pd.DatetimeIndex(levels.groupby(levels.index.to_period("M")).apply(lambda d: d.index[-1]).values)
    rows = []
    for t0, t1 in zip(ends[:-1], ends[1:]):
        past = r.loc[:t0].dropna()
        if len(past) < 250:
            continue
        var = stats.norm.ppf(0.95) * past.iloc[-250:].std() * np.sqrt(21)
        ret = levels.loc[t1] / levels.loc[t0] - 1
        rows.append((t1, var, ret, ret < -var))
    return pd.DataFrame(rows, columns=["month", "var", "return", "exceedance"]).set_index("month")


def kupiec(n, x, p):
    phat = x / n
    l0 = (n - x) * np.log(1 - p) + x * np.log(p)
    l1 = ((n - x) * np.log(1 - phat) if x < n else 0.0) + (x * np.log(phat) if x > 0 else 0.0)
    lr = -2 * (l0 - l1)
    return lr, stats.chi2.sf(lr, 1)


def christoffersen(flags):
    i = np.asarray(flags, dtype=int)
    a, b = i[:-1], i[1:]
    n00, n01 = int(((a == 0) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    n10, n11 = int(((a == 1) & (b == 0)).sum()), int(((a == 1) & (b == 1)).sum())

    def ll(k0, k1, p):
        return (k0 * np.log(1 - p) if k0 else 0.0) + (k1 * np.log(p) if k1 else 0.0)

    pi = (n01 + n11) / (len(i) - 1)
    p01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    lr = -2 * (ll(n00 + n10, n01 + n11, pi) - ll(n00, n01, p01) - ll(n10, n11, p11))
    return lr, stats.chi2.sf(lr, 1), (n00, n01, n10, n11)


def daily_backtest(r, model, c, window=250):
    x = r.to_numpy()
    if model == "historical":
        var = np.array([-np.quantile(x[t - window:t], 1 - c) for t in range(window, len(x))])
    else:
        ew = np.sqrt(r.pow(2).ewm(alpha=0.06, adjust=False).mean()).to_numpy()
        var = stats.norm.ppf(c) * ew[window - 1:-1]
    out = x[window:]
    return out, var, out < -var


def discrete(outcomes, probs, c):
    loss = -np.asarray(outcomes, float)
    p = np.asarray(probs, float)
    order = np.argsort(loss)
    loss, p = loss[order], p[order]
    cdf = np.cumsum(p)
    k = int(np.searchsorted(cdf, c - 1e-12))
    var = loss[k]
    es = ((loss * p)[loss > var].sum() + var * (cdf[k] - c)) / (1 - c)
    return var, es


if __name__ == "__main__":
    env = pd.read_csv(V1 + "environments/regime_change_market.csv", parse_dates=["date"]).set_index("date")["index"]
    m = monthly(env)
    print(m.round(4).to_string())
    last = m.loc["2025-06-30":"2026-05-29"]
    x = int(last.exceedance.sum())
    print("window", last.index[0].date(), last.index[-1].date(), len(last), "exceedances", x)
    print("binomial P(X>=x)", stats.binom.sf(x - 1, 12, 0.05), "kupiec", kupiec(12, x, 0.05))
    exc = last[last.exceedance]
    print("exceedance months", [(d.date(), round(-r, 4), round(v, 4)) for d, r, v in zip(exc.index, exc["return"], exc["var"])])
    print("mean loss", round(-exc["return"].mean(), 4), "mean var", round(exc["var"].mean(), 4))
    print("whole 24 months exceedances", int(m.exceedance.sum()), "binomial", stats.binom.sf(int(m.exceedance.sum()) - 1, len(m), 0.05))
    idx = pd.read_csv(V1 + "market/index.csv", parse_dates=["date"]).set_index("date")["level"]
    r = idx.pct_change().iloc[1:]
    for c in (0.95, 0.99):
        q = np.quantile(r, 1 - c)
        tail = r[r <= q]
        print(f"index {c}: VaR {-q:.4f} ES {-tail.mean():.4f} ({len(tail)} returns), normal ES/VaR {stats.norm.pdf(stats.norm.ppf(c)) / (1 - c) / stats.norm.ppf(c):.3f}, hist ES/VaR {tail.mean() / q:.3f}")
    for c in (0.95, 0.99):
        for model in ("historical", "ewma"):
            out, var, flags = daily_backtest(r, model, c)
            lr, p = kupiec(len(out), int(flags.sum()), 1 - c)
            li, pi, counts = christoffersen(flags)
            print(f"daily {model} {c}: n {len(out)} x {int(flags.sum())} kupiec {lr:.3f} p {p:.4f}; ind {li:.3f} p {pi:.4f} "
                  f"{counts}; cc p {stats.chi2.sf(lr + li, 2):.4f}; mean exceedance loss {-out[flags].mean():.4f} "
                  f"mean VaR then {var[flags].mean():.4f}")
    note = ([50_000, -600_000], [0.96, 0.04])
    pair = ([100_000, -550_000, -1_200_000], [0.96 ** 2, 2 * 0.96 * 0.04, 0.04 ** 2])
    print("one note", discrete(*note, 0.95), "pair", discrete(*pair, 0.95))
    print("one note 99%", discrete(*note, 0.99), "pair 99%", discrete(*pair, 0.99))
