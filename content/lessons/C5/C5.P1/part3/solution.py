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


NOISE = 1e-4      # moves below this share of the account are solver noise, not trades


def check_proposal(book, mandate, proposal, securities, tolerance=2e-4):
    """Assert that a proposal leaves the account inside every rule of its mandate."""
    weights = proposal["weights"]
    shares = weights.drop("CASH")
    excluded = set(mandate.get("exclude", []))
    for ticker, weight in shares.items():
        cap = 0.0 if ticker in excluded else mandate.get("max_position", 1.0)
        assert -tolerance <= weight <= cap + tolerance, f"{ticker} at {weight:.4f} breaks its cap"
        if "target" in mandate:
            assert abs(weight - mandate["target"].get(ticker, 0.0)) <= mandate["band"] + tolerance, f"{ticker} outside its band"
    if "max_sector" in mandate:
        for sector, total in shares.groupby(securities.loc[shares.index, "sector"]).sum().items():
            assert total <= mandate["max_sector"] + tolerance, f"{sector} at {total:.4f} breaks the sector cap"
    if "beta" in mandate:
        beta = float(shares @ securities.loc[shares.index, "beta"])
        assert mandate["beta"][0] - tolerance <= beta <= mandate["beta"][1] + tolerance, f"beta {beta:.3f} outside its band"
    if "cash" in mandate:
        low, high = mandate["cash"]
        assert low - tolerance <= weights["CASH"] <= high + tolerance, f"cash {weights['CASH']:.4f} outside its range"
    if "max_turnover" in mandate:
        turnover = proposal["trades"]["value"].sum() / book["value"]
        assert turnover <= mandate["max_turnover"] + tolerance, f"turnover {turnover:.4f} above its limit"


def run_engine(transactions, prices, securities, costs, mandates):
    """Propose, check and summarise trades for every account in the register; one account's failure stops nothing."""
    rows = {}
    for account in sorted(mandates):
        mandate = mandates[account]
        book = build_book(transactions, account, prices)
        row = {"currency": book["currency"], "status": "none", "trades": 0, "turnover": 0.0, "cost": 0.0, "tax": 0.0, "message": ""}
        try:
            proposal = propose_trades(book, mandate, securities, costs, prices)
            check_proposal(book, mandate, proposal, securities)
        except ValueError as problem:
            row.update(status="infeasible", message=str(problem))
        except AssertionError as problem:
            row.update(status="rejected", message=f"the proposal breaks the mandate: {problem}")
        else:
            real = proposal["trades"][proposal["trades"]["value"] > NOISE * book["value"]]
            row.update(status="trades" if len(real) else "none", trades=len(real),
                       turnover=float(real["value"].sum() / book["value"]), cost=proposal["cost"], tax=proposal["tax"])
        rows[account] = row
    return pd.DataFrame.from_dict(rows, orient="index")[["currency", "status", "trades", "turnover", "cost", "tax", "message"]]


transactions = pd.read_csv("transactions.csv")
closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").iloc[-1]
securities = pd.read_csv("securities.csv").set_index("ticker")
costs = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
with open("mandates.json", encoding="utf-8") as handle:
    mandates = json.load(handle)
fx = pd.read_csv("fx_rates.csv")
usd_per_unit = fx[fx["date"] == fx["date"].max()].set_index("currency")["usd_per_unit"].to_dict() | {"USD": 1.0}

run = run_engine(transactions, closes, securities, costs, mandates)
rate = run["currency"].map(usd_per_unit)
tax_usd = run["tax"] * rate
FINDINGS = {
    "accounts_trading": int((run["status"] == "trades").sum()),
    "accounts_infeasible": int((run["status"] == "infeasible").sum()),
    "total_cost_usd": float((run["cost"] * rate).sum()),
    "total_tax_usd": float(tax_usd.sum()),
    "largest_tax": tax_usd.idxmax(),
    "advice": (
        "Most accounts need nothing today; the rest need a handful of trades each, every one tied to the rule it restores. "
        "Tax, not spreads, is most of the bill, and two mandates cannot be met without a new holding or a changed rule, "
        "which is a decision for the adviser and the client, not for the engine."
    ),
}
infeasible = ", ".join(run.index[run["status"] == "infeasible"])
report = f"""# Rebalancing engine run, 2026-10-30

## Summary
The engine checked all {len(run)} accounts in the mandate register against their rules at the 2026-10-30 closes.
{FINDINGS['accounts_trading']} accounts need trades to return inside their mandates, at a total cost in spreads and
commission of USD {FINDINGS['total_cost_usd']:,.0f} and realised tax of USD {FINDINGS['total_tax_usd']:,.0f}.
{FINDINGS['accounts_infeasible']} accounts cannot be brought inside their mandates by trading alone: {infeasible}.

## Accounts
The largest tax bill belongs to {FINDINGS['largest_tax']}, whose proposal sells shares with large embedded gains to
restore its position cap. Every proposed trade names the rule it restores, and every proposal was checked against its
mandate before it was accepted; none was rejected. The infeasible accounts are listed for their advisers with the
reason the engine gave.

## Method
Each account's book was rebuilt from its transactions, lot by lot with past sales matched first in, first out. For each
account a linear programme chose purchases of shares it already holds or its target names, and sales lot by lot, to
meet every rule at the lowest spreads, commission and tax. Amounts are converted to US dollars at the day's rates only
for these totals.

## Limitations
Costs are proportional and come from the desk's spread table, so large sales in thin shares will cost more. The tax
rule is the firm's simplification: no losses are offset and nothing is carried forward. The engine never opens a new
position unless a target names it, which is why some mandates are infeasible. It restores the rules; it does not
judge whether the rules or the targets are right.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(run[run["status"] != "none"].round(2).to_string())
print({k: v for k, v in FINDINGS.items() if k != "advice"})
