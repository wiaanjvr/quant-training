"""C4.2 (Portfolio weights and portfolio returns): every figure quoted in the lesson's prose, from the frozen data.

The `balanced` model (MWEI 0.55, SGBE 0.35, KGLD 0.10; c4_definitions.md section 3), rebalanced at the close of the
last business day of each month, over the last year (returns dated 2025-10-31 to 2026-10-30), in EUR and in USD.
Run with the sandbox interpreter. No files are written: C4.2 uses the shared datasets only.
"""
import numpy as np
import pandas as pd

D = "/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
NAV = pd.read_csv(D + "finance/fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FX = pd.read_csv(D + "market/fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
FX["USD"] = 1.0
TARGET = pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10})
START, END = pd.Timestamp("2025-10-30"), pd.Timestamp("2026-10-30")


def month_ends(index):
    s = pd.Series(index, index=index)
    return set(s.groupby([index.year, index.month]).max())


def simulate(rets, target, rebalance):
    w = target.reindex(rets.columns).to_numpy(dtype=float)
    growth, contrib, out, weights = 1.0, np.zeros(len(w)), [], []
    for d, row in zip(rets.index, rets.to_numpy()):
        weights.append(w.copy())
        rp = float(w @ row)
        out.append(rp)
        contrib += growth * w * row
        growth *= 1 + rp
        w = w * (1 + row) / (1 + rp)
        if d in rebalance:
            w = target.reindex(rets.columns).to_numpy(dtype=float)
    return pd.Series(out, index=rets.index), pd.DataFrame(weights, index=rets.index, columns=rets.columns), pd.Series(contrib, index=rets.columns)


def base_returns(base):
    s = 1 / FX[base]                                  # base-currency price of one US dollar
    return (1 + NAV.pct_change()).mul(s / s.shift(1), axis=0) - 1


if __name__ == "__main__":
    me = month_ends(NAV.index)
    for base in ("EUR", "USD"):
        r = base_returns(base)[list(TARGET.index)]
        r = r.loc[(r.index > START) & (r.index <= END)]
        rp, W, c = simulate(r, TARGET, me)
        total = (1 + rp).prod() - 1
        print(f"{base}: {len(r)} days {r.index[0].date()} to {r.index[-1].date()}  total {total:.4f}")
        print("   contributions", c.round(4).to_dict(), "sum", round(c.sum(), 6))
        print("   sum of daily contributions", round(float((W * r).sum().sum()), 4),
              " start weight x period return", round(float((TARGET * ((1 + r).prod() - 1)).sum()), 4))
        print("   period returns", ((1 + r).prod() - 1).round(4).to_dict())
        print("   MWEI weight range", round(W["MWEI"].min(), 4), round(W["MWEI"].max(), 4),
              " SGBE", round(W["SGBE"].min(), 4), round(W["SGBE"].max(), 4))
        daily = (r * TARGET).sum(axis=1)
        bh, _, cbh = simulate(r, TARGET, set())
        print("   daily-rebalanced total", round((1 + daily).prod() - 1, 4), " buy-and-hold total", round((1 + bh).prod() - 1, 4))
    eur_per_usd = 1 / FX["EUR"]
    print("EUR per USD", round(eur_per_usd.loc[START], 4), "->", round(eur_per_usd.loc[END], 4),
          "change", round(eur_per_usd.loc[END] / eur_per_usd.loc[START] - 1, 4))
    # currency split in EUR (market = local return, currency = base minus local)
    rl = NAV.pct_change()[list(TARGET.index)]
    rl = rl.loc[(rl.index > START) & (rl.index <= END)]
    rb = base_returns("EUR")[list(TARGET.index)].loc[rl.index]
    rp, W, _ = simulate(rb, TARGET, me)
    g = np.r_[1.0, np.cumprod(1 + rp.to_numpy())[:-1]]
    market = (W * rl).mul(g, axis=0).sum()
    currency = (W * (rb - rl)).mul(g, axis=0).sum()
    print("EUR split market", market.round(4).to_dict(), "currency", currency.round(4).to_dict(),
          "totals", round(market.sum(), 4), round(currency.sum(), 4), round(market.sum() + currency.sum(), 6))
    # one day example for the understand: first day of the window
    d = rb.index[0]
    print("first day", d.date(), "weights", W.loc[d].round(4).to_dict(), "returns", rb.loc[d].round(5).to_dict(),
          "portfolio", round(float(W.loc[d] @ rb.loc[d]), 6))

    # C4.2 master: the flagship model for a rand client over its whole history, split into market and currency.
    flag = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
    local = NAV.pct_change()[list(flag.index)].iloc[1:]
    zar = base_returns("ZAR")[list(flag.index)].loc[local.index]
    rp, W, c = simulate(zar, flag, month_ends(local.index))
    g = np.r_[1.0, np.cumprod(1 + rp.to_numpy())[:-1]]
    mk = (W * local).mul(g, axis=0).sum()
    cu = (W * (zar - local)).mul(g, axis=0).sum()
    print("flagship ZAR", local.index[0].date(), local.index[-1].date(), "total", round((1 + rp).prod() - 1, 4),
          "market", round(mk.sum(), 4), "currency", round(cu.sum(), 4), "by fund", (mk + cu).round(4).to_dict())
    usd = NAV.pct_change()[list(flag.index)].iloc[1:]
    rpu, _, _ = simulate(usd, flag, month_ends(local.index))
    zpd = 1 / FX["ZAR"]
    print("   flagship USD", round((1 + rpu).prod() - 1, 4), " rand per dollar", round(zpd.iloc[0], 3), "->", round(zpd.iloc[-1], 3))
