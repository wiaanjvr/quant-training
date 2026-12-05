"""C5.P1 (The rebalancing engine): every figure the project quotes. All 72 accounts at the 2026-10-30 closes, the register
mandates.json (gen_p1.py), one-way costs from cost_model.csv; c5b_common.engine_lp (scipy linprog, HiGHS) per account;
USD totals at the last usd_per_unit in fx_rates.csv."""
import json

import numpy as np
import pandas as pd

from c5b_common import D, LESSONS, book_of, cost_model, engine_lp, local_closes, one_way_cost, securities

tx = pd.read_csv(D / "market/transactions.csv")
px = local_closes().iloc[-1]
sec = securities()
cm = cost_model()
costs = pd.Series(one_way_cost(cm.spread_bps), index=cm.index)
register = json.load(open(LESSONS / "C5.P1/part2/files/mandates.json"))
fx = pd.read_csv(D / "market/fx_rates.csv")
rate = fx[fx.date == fx.date.max()].set_index("currency")["usd_per_unit"].to_dict() | {"USD": 1.0}
rows = []
for account, mandate in register.items():
    book = book_of(tx, account, px)
    r = engine_lp(book, mandate, sec, costs)
    if r is None:
        rows.append((account, "infeasible", 0, 0.0, 0.0, book["currency"]))
        continue
    big = np.abs(r["w"] - r["w0"]) > 1e-4
    rows.append((account, "trades" if big.any() else "none", int(big.sum()), r["cost"] * rate[book["currency"]],
                 r["tax"] * rate[book["currency"]], book["currency"]))
df = pd.DataFrame(rows, columns=["account", "status", "trades", "cost_usd", "tax_usd", "currency"]).set_index("account")
print(df.status.value_counts().to_dict())
print(f"total cost USD {df.cost_usd.sum():,.0f}, total tax USD {df.tax_usd.sum():,.0f}, largest tax {df.tax_usd.idxmax()}")
print("infeasible:", list(df.index[df.status == "infeasible"]))
book = book_of(tx, "ACC0013", px)
print(f"Goldfarb book: {len(book['lots'])} lots, cash {book['cash']:,.2f}, value {book['value']:,.2f}")
book = book_of(tx, "ACC0028", px)
r = engine_lp(book, register["ACC0028"], sec, costs)
print(f"ACC0028: cost {r['cost']:,.2f} {book['currency']}, tax {r['tax']:,.2f}")
