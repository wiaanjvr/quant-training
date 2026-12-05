"""C5.7 (Transaction costs and turnover): every figure the lesson quotes. The 24 USD shares, base USD; the committee's
target (target.csv, gen_c57.py); covariance = 252 x the sample covariance of daily returns 2023-11-02 to 2026-10-30;
delta 4; cap 10%; one-way costs = half the spread + 10 bp (cost_model.csv); tax 20% on the positive gain of each lot
sold; the Goldfarb Family Office (ACC0013) and the Chen-Whitfield Family (ACC0020) valued at the 2026-10-30 closes.
Reference: c5b_common.rebalance_qp (exact, certified by a Frank-Wolfe gap)."""
import numpy as np
import pandas as pd

from c5b_common import LESSONS, cost_model, local_closes, one_way_cost, rebalance_qp, usd_returns

r = usd_returns()
T = list(r.columns)
S = r.cov().to_numpy() * 252
F = LESSONS / "C5.7/files"
target = pd.read_csv(F / "target.csv").set_index("ticker")["weight"].reindex(T).fillna(0).to_numpy()
px = local_closes().iloc[-1]
cm = cost_model()
normal, crisis = one_way_cost(cm.loc[T, "spread_bps"]), one_way_cost(cm.loc[T, "crisis_spread_bps"])
print("USD one-way costs, bp: normal", (normal * 1e4).min(), "to", (normal * 1e4).max(), "crisis", (crisis * 1e4).min(), "to", (crisis * 1e4).max())


def book(name):
    lots = pd.read_csv(LESSONS / name)
    lots["price"] = px[lots.ticker].to_numpy()
    V = float((lots.quantity * lots.price).sum())
    w0 = ((lots.quantity * lots.price).groupby(lots.ticker).sum().reindex(T).fillna(0) / V).to_numpy()
    L = (np.array([T.index(t) for t in lots.ticker]), (lots.quantity * lots.price / V).to_numpy(),
         np.maximum(0, 1 - lots.cost / lots.price).to_numpy())
    return lots, V, w0, L


def UT(w):
    d = w - target
    return -2 * d @ S @ d


def show(label, res, V, w0, L, c, rate=0.2):
    w, s, obj = res
    tax = rate * (s * L[2]).sum() * V if len(s) == len(L[2]) else 0.0
    cost = (c * np.abs(w - w0)).sum() * V
    print(f"{label:28s} turnover {np.abs(w - w0).sum():.3f} tracking {UT(w):.4%} tax {tax:,.0f} cost {cost:,.0f} holdings {(w > 1e-6).sum()}")
    return w, tax, cost


def hifo_tax(lots, w0, w, V, rate=0.2):
    tax = 0.0
    for i, t in enumerate(T):
        sell = max(0.0, w0[i] - w[i]) * V
        for row in lots[lots.ticker == t].sort_values("cost", ascending=False).itertuples():
            if sell <= 1e-9:
                break
            v = min(sell, row.quantity * row.price)
            tax += rate * max(0.0, row.price - row.cost) * v / row.price
            sell -= v
    return tax


lots, V, w0, L = book("C5.7/files/lots_goldfarb.csv")
print(f"Goldfarb: value {V:,.0f}, {len(lots)} lots, unrealised gain {(lots.quantity * (lots.price - lots.cost)).sum():,.0f}, holdings {(w0 > 0).sum()}")
print("over the cap:", {t: round(x, 4) for t, x in zip(T, w0) if x > 0.10})
print(f"tracking now {UT(w0):.4%}, tracking error {np.sqrt(-UT(w0) / 2):.2%}, turnover to target {np.abs(w0 - target).sum():.3f}")
print(f"full move: tax {hifo_tax(lots, w0, target, V):,.0f}, cost {(normal * np.abs(target - w0)).sum() * V:,.0f}, "
      f"together {(hifo_tax(lots, w0, target, V) + (normal * np.abs(target - w0)).sum() * V) / V:.2%} of the account")
show("cost-aware, no tax", rebalance_qp(w0, target, S, normal, cap=0.10), V, w0, L, normal, 0)
show("cost-aware, turnover 0.2", rebalance_qp(w0, target, S, normal, cap=0.10, max_turnover=0.2), V, w0, L, normal, 0)
print("turnover 0.1 feasible:", rebalance_qp(w0, target, S, normal, cap=0.10, max_turnover=0.1) is not None,
      "| least turnover that restores the cap:", 2 * sum(max(0, x - 0.10) for x in w0))
w, tax, cost = show("tax-aware, H = 1", rebalance_qp(w0, target, S, normal, lots=L, tax_rate=0.2, cap=0.10), V, w0, L, normal)
print(f"   captured {(UT(w) - UT(w0)) / -UT(w0):.1%} of the gap; tax as a share of the full move's {tax / hifo_tax(lots, w0, target, V):.1%}")
show("tax-aware, H = 3", rebalance_qp(w0, target, S, normal, lots=L, tax_rate=0.2, cap=0.10, horizon=3), V, w0, L, normal)
show("tax-aware, crisis spreads", rebalance_qp(w0, target, S, crisis, lots=L, tax_rate=0.2, cap=0.10), V, w0, L, crisis)
ald = lots[lots.ticker == "ALD"]
print("ALD price", px["ALD"], "lots", ald[["acquired", "quantity", "cost"]].to_dict("records"),
      "tax per share sold", [round(0.2 * max(0, px["ALD"] - c), 3) for c in ald.cost])

lots, V, w0, L = book("C5.7/master/files/lots_chen_whitfield.csv")
print(f"\nChen-Whitfield: value {V:,.0f}, {len(lots)} lots, gain {(lots.quantity * (lots.price - lots.cost)).sum():,.0f}, tracking now {UT(w0):.4%}")
mtn = (0.2 * cm.loc[T, "volume"] * px[T]).to_numpy() / V
mtc = (0.2 * cm.loc[T, "crisis_volume"] * px[T]).to_numpy() / V
w, tax, cost = show("normal day", rebalance_qp(w0, target, S, normal, lots=L, tax_rate=0.2, cap=0.10, max_trade=mtn), V, w0, L, normal)
print("   trades at the participation limit:", [t for i, t in enumerate(T) if abs(abs(w[i] - w0[i]) - mtn[i]) < 1e-7])
print("crisis day, 10% cap: feasible", rebalance_qp(w0, target, S, crisis, lots=L, tax_rate=0.2, cap=0.10, max_trade=mtc) is not None)
ia = T.index("ALD")
print(f"ALD: {w0[ia]:.4f} of the account, needs {(w0[ia] - 0.10) * V:,.0f} sold, crisis limit {mtc[ia] * V:,.0f} a day, "
      f"days {int(np.ceil((w0[ia] - 0.10) / mtc[ia]))}, normal limit {mtn[ia] * V:,.0f}")
capv = np.full(len(T), 0.10)
capv[ia] = w0[ia] - mtc[ia]
w, tax, cost = show("crisis day one", rebalance_qp(w0, target, S, crisis, lots=L, tax_rate=0.2, cap=capv, max_trade=mtc), V, w0, L, crisis)
print("   ALD after", w[ia], "trades at the limit:", [t for i, t in enumerate(T) if abs(abs(w[i] - w0[i]) - mtc[i]) < 1e-7])
