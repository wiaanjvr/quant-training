import json

import numpy as np
import pandas as pd
from scipy.optimize import linprog


def build_book(transactions, account, prices):
    """An account's open lots (sales matched first in, first out), cash, prices of the shares held and value."""
    rows = transactions[transactions["account_id"] == account]
    open_lots = {}
    for row in rows[rows["type"].isin(["BUY", "SELL"])].itertuples():
        book = open_lots.setdefault(row.ticker, [])
        if row.type == "BUY":
            book.append([row.date, float(row.quantity), float(row.price)])
            continue
        to_sell = float(row.quantity)
        while to_sell > 1e-9:
            if book[0][1] <= to_sell + 1e-9:
                to_sell -= book[0][1]
                book.pop(0)
            else:
                book[0][1] -= to_sell
                to_sell = 0.0
    lots = pd.DataFrame([(t, d, q, c) for t, book in open_lots.items() for d, q, c in book if q > 1e-9],
                        columns=["ticker", "acquired", "quantity", "cost"])
    lots = lots.sort_values(["ticker", "acquired"]).reset_index(drop=True)
    held = prices.reindex(sorted(set(lots["ticker"])))
    cash = float(rows["amount"].sum())
    value = float((lots["quantity"] * held[lots["ticker"]].to_numpy()).sum() + cash)
    return {"account": account, "currency": rows["currency"].iloc[0], "lots": lots, "cash": cash, "prices": held, "value": value}


def book_weights(book):
    """Each held share's value, and the cash, as shares of the book's value."""
    lots = book["lots"]
    values = (lots["quantity"] * book["prices"][lots["ticker"]].to_numpy()).groupby(lots["ticker"]).sum()
    return pd.concat([values, pd.Series({"CASH": book["cash"]})]) / book["value"]


PRECEDENCE = ["exclude", "max_position", "max_sector", "beta_ceiling", "beta_floor", "band", "cash_floor", "cash_ceiling"]
SELL_REASONS = {"exclude", "max_position", "max_sector", "beta_ceiling", "band", "cash_floor"}
BUY_REASONS = {"band", "beta_floor", "cash_ceiling"}


def propose_trades(book, mandate, securities, costs, prices):
    """The cheapest trades, in spreads, commission and tax, that bring the account inside its mandate."""
    lots = book["lots"].reset_index(drop=True)
    target = mandate.get("target", {})
    universe = sorted(set(lots["ticker"]) | set(target))
    n, L = len(universe), len(lots)
    V = book["value"]
    price = prices.reindex(universe)
    lot_price = price[lots["ticker"]].to_numpy(dtype=float)
    lot_weight = lots["quantity"].to_numpy(dtype=float) * lot_price / V
    owner = np.array([universe.index(t) for t in lots["ticker"]], dtype=int)
    M = np.zeros((n, L))
    M[owner, np.arange(L)] = 1.0
    w0, c0 = M @ lot_weight, book["cash"] / V
    cost = costs.reindex(universe).to_numpy(dtype=float)
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(dtype=float) / lot_price)
    rate = mandate.get("tax_rate", 0.0)
    excluded = set(mandate.get("exclude", []))
    sector = securities.loc[universe, "sector"]
    beta = securities.loc[universe, "beta"].to_numpy(dtype=float)

    # Variables x = (buys b per share, sales s per lot), as weights of V: w = w0 + b - M s,
    # cash = c0 - (1 + cost)'b + (1 - cost[owner])'s.
    Wb, Ws = np.eye(n), -M
    cb, cs = -(1 + cost), 1 - cost[owner]
    A, limit = [], []
    for i, ticker in enumerate(universe):
        A.append(np.r_[Wb[i], Ws[i]])
        limit.append((0.0 if ticker in excluded else mandate.get("max_position", 1.0)) - w0[i])
        if "target" in mandate:
            t = target.get(ticker, 0.0)
            A += [np.r_[Wb[i], Ws[i]], -np.r_[Wb[i], Ws[i]]]
            limit += [t + mandate["band"] - w0[i], -(t - mandate["band"] - w0[i])]
    if "max_sector" in mandate:
        for k in sorted(set(sector)):
            member = (sector == k).to_numpy(dtype=float)
            A.append(np.r_[member @ Wb, member @ Ws])
            limit.append(mandate["max_sector"] - member @ w0)
    if "beta" in mandate:
        lo, hi = mandate["beta"]
        A += [np.r_[beta @ Wb, beta @ Ws], -np.r_[beta @ Wb, beta @ Ws]]
        limit += [hi - beta @ w0, -(lo - beta @ w0)]
    if "cash" in mandate:
        lo, hi = mandate["cash"]
        A += [np.r_[cb, cs], -np.r_[cb, cs]]
        limit += [hi - c0, -(lo - c0)]
    if "max_turnover" in mandate:                       # buys and sales together, as a share of V
        A.append(np.ones(n + L))
        limit.append(mandate["max_turnover"])
    bounds = [(0.0, 0.0 if t in excluded else None) for t in universe] + [(0.0, x) for x in lot_weight]
    result = linprog(V * np.r_[cost, cost[owner] + rate * gain], A_ub=np.array(A), b_ub=np.array(limit),
                     bounds=bounds, method="highs")
    if result.status == 2:
        raise ValueError(f"infeasible: no trades bring {book['account']} inside its mandate")
    buys, sold = result.x[:n], result.x[n:]
    w = w0 + buys - M @ sold
    cash = c0 + cb @ buys + cs @ sold

    binding = {"exclude": excluded}
    if "max_position" in mandate:
        binding["max_position"] = {t for i, t in enumerate(universe) if w[i] >= mandate["max_position"] - 1e-7}
    if "max_sector" in mandate:
        full = {k for k in set(sector) if w[(sector == k).to_numpy()].sum() >= mandate["max_sector"] - 1e-7}
        binding["max_sector"] = {t for t in universe if sector[t] in full}
    if "beta" in mandate:
        binding["beta_ceiling"] = set(universe) if beta @ w >= mandate["beta"][1] - 1e-7 else set()
        binding["beta_floor"] = set(universe) if beta @ w <= mandate["beta"][0] + 1e-7 else set()
    if "target" in mandate:
        binding["band"] = {t for i, t in enumerate(universe)
                           if abs(w[i] - target.get(t, 0.0)) >= mandate["band"] - 1e-7}
    if "cash" in mandate:
        binding["cash_floor"] = set(universe) if cash <= mandate["cash"][0] + 1e-7 else set()
        binding["cash_ceiling"] = set(universe) if cash >= mandate["cash"][1] - 1e-7 else set()

    rows, sales = [], []
    for i, ticker in enumerate(universe):
        change = w[i] - w0[i]
        if abs(change) <= 1e-9:
            continue
        side = "buy" if change > 0 else "sell"
        allowed = BUY_REASONS if side == "buy" else SELL_REASONS
        reason = next((r for r in PRECEDENCE if r in allowed and ticker in binding.get(r, set())), "unexplained")
        mine = np.where(owner == i)[0]
        tax = float(V * rate * gain[mine] @ sold[mine]) if side == "sell" else 0.0
        rows.append((ticker, side, abs(change) * V / price[ticker], abs(change) * V, V * cost[i] * abs(change), tax, reason))
    for k in np.where(sold > 1e-12)[0]:
        sales.append((lots["ticker"][k], lots["acquired"][k], sold[k] * V / lot_price[k]))
    trades = pd.DataFrame(rows, columns=["ticker", "side", "quantity", "value", "cost", "tax", "reason"])
    weights = pd.concat([pd.Series(w, index=universe), pd.Series({"CASH": cash})])
    assert all(trades["reason"] != "unexplained"), "a trade binds no rule: the proposal is not minimal"
    return {"trades": trades, "sales": pd.DataFrame(sales, columns=["ticker", "acquired", "quantity"]),
            "weights": weights, "cost": float(trades["cost"].sum()), "tax": float(trades["tax"].sum())}


transactions = pd.read_csv("transactions.csv")
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").iloc[-1]
securities = pd.read_csv("securities.csv").set_index("ticker")
model = pd.read_csv("cost_model.csv").set_index("ticker")
costs = model["spread_bps"] / 2 / 1e4 + 0.0010
with open("mandates.json", encoding="utf-8") as handle:
    mandates = json.load(handle)

for account in ("ACC0006", "ACC0028", "ACC0068"):
    plan = propose_trades(build_book(transactions, account, closes), mandates[account], securities, costs, closes)
    print(account, f"cost {plan['cost']:,.2f}, tax {plan['tax']:,.2f}")
    print(plan["trades"].round(2).to_string(index=False))
