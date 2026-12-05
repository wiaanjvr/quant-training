import json

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

TX = pd.read_csv("transactions.csv")
_closes = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
CLOSES = _closes.iloc[-1]
SEC = pd.read_csv("securities.csv").set_index("ticker")
COSTS = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
_fx = pd.read_csv("fx_rates.csv")
RATE = _fx[_fx["date"] == _fx["date"].max()].set_index("currency")["usd_per_unit"].to_dict() | {"USD": 1.0}
with open("mandates.json", encoding="utf-8") as _handle:
    REGISTER = json.load(_handle)
FIELDS = {"accounts_trading": "number", "accounts_infeasible": "number", "total_cost_usd": "number", "total_tax_usd": "number",
          "largest_tax": tuple(sorted(REGISTER)), "advice": "text"}
OPT, NOISE = 2e-6, 1e-4


def fifo(transactions, account, prices):
    rows = transactions[transactions["account_id"] == account]
    queues = {}
    for row in rows[rows["type"].isin(["BUY", "SELL"])].itertuples():
        if row.type == "BUY":
            queues.setdefault(row.ticker, []).append([row.date, float(row.quantity), float(row.price)])
        else:
            left = float(row.quantity)
            while left > 1e-9:
                take = min(left, queues[row.ticker][0][1])
                queues[row.ticker][0][1] -= take
                left -= take
                if queues[row.ticker][0][1] <= 1e-9:
                    queues[row.ticker].pop(0)
    lots = pd.DataFrame([(t, d, q, c) for t in sorted(queues) for d, q, c in queues[t] if q > 1e-9],
                        columns=["ticker", "acquired", "quantity", "cost"])
    cash = float(rows["amount"].sum())
    return lots, cash, float((lots["quantity"] * prices[lots["ticker"]].to_numpy()).sum() + cash), rows["currency"].iloc[0]


def reference(transactions, account, prices, mandate):
    """(status, cheapest cost + tax, value, currency) by the engine's linear programme, built independently."""
    lots, cash, V, currency = fifo(transactions, account, prices)
    target = mandate.get("target", {})
    U = sorted(set(lots["ticker"]) | set(target))
    n, L = len(U), len(lots)
    lp = prices[lots["ticker"]].to_numpy(float)
    lw = lots["quantity"].to_numpy(float) * lp / V
    owner = np.array([U.index(t) for t in lots["ticker"]], dtype=int)
    M = np.zeros((n, L))
    M[owner, np.arange(L)] = 1.0
    w0, c0, c = M @ lw, cash / V, COSTS.reindex(U).to_numpy(float)
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(float) / lp)
    ex = set(mandate.get("exclude", []))
    wrow = np.hstack([np.eye(n), -M])
    G, h = [], []
    for i, t in enumerate(U):
        G.append(wrow[i]); h.append((0.0 if t in ex else mandate.get("max_position", 1.0)) - w0[i])
        if "target" in mandate:
            G += [wrow[i], -wrow[i]]
            h += [target.get(t, 0.0) + mandate["band"] - w0[i], -(target.get(t, 0.0) - mandate["band"] - w0[i])]
    sector = SEC.loc[U, "sector"]
    for k in sorted(set(sector)) if "max_sector" in mandate else []:
        mask = (sector == k).to_numpy(float)
        G.append(mask @ wrow); h.append(mandate["max_sector"] - mask @ w0)
    if "beta" in mandate:
        beta = SEC.loc[U, "beta"].to_numpy(float)
        G += [beta @ wrow, -(beta @ wrow)]; h += [mandate["beta"][1] - beta @ w0, -(mandate["beta"][0] - beta @ w0)]
    if "cash" in mandate:
        crow = np.r_[-(1 + c), 1 - c[owner]]
        G += [crow, -crow]; h += [mandate["cash"][1] - c0, -(mandate["cash"][0] - c0)]
    if "max_turnover" in mandate:
        G.append(np.ones(n + L)); h.append(mandate["max_turnover"])
    bounds = [(0.0, 0.0 if t in ex else None) for t in U] + [(0.0, x) for x in lw]
    res = linprog(V * np.r_[c, c[owner] + mandate.get("tax_rate", 0.0) * gain], A_ub=np.array(G), b_ub=np.array(h),
                  bounds=bounds, method="highs")
    if res.status == 2:
        return "infeasible", 0.0, V, currency
    moves = np.abs(res.x[:n] - M @ res.x[n:])
    return ("trades" if moves.max(initial=0.0) > NOISE else "none"), float(res.fun), V, currency


def compared(s, transactions, prices, mandates, label):
    got = s.call("run_engine", transactions, prices, SEC, COSTS, mandates)
    columns = ["currency", "status", "trades", "turnover", "cost", "tax", "message"]
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == sorted(mandates) and set(columns) <= set(got.columns),
                f"`run_engine({label})` should return a DataFrame indexed by every account id in sorted order with columns "
                f"{columns}; it returned {short(got)}.")
    for account in sorted(mandates):
        status, best, V, currency = reference(transactions, account, prices, mandates[account])
        row = got.loc[account]
        expect.equal(row["status"], status, what=f"run_engine({label}).loc['{account}', 'status']")
        expect.equal(row["currency"], currency, what=f"run_engine({label}).loc['{account}', 'currency']")
        if status == "trades":
            total = float(row["cost"]) + float(row["tax"])
            expect.true(abs(total - best) <= OPT * V + 0.01, f"`run_engine({label})` for {account}: cost and tax {total:,.2f}, "
                        f"but the cheapest proposal meeting its mandate costs {best:,.2f}.")
            expect.true(int(row["trades"]) >= 1 and float(row["turnover"]) > 0, f"`run_engine({label})` for {account}: a status of "
                        "'trades' needs at least one trade and some turnover.")
        if status == "infeasible":
            expect.true(isinstance(row["message"], str) and len(row["message"]) > 0,
                        f"`run_engine({label})` for {account}: an infeasible account needs a message saying why.")
    return got


@check("The register at 2026-10-30", concept="opt.mandate_constraints",
       feedback="For each account: build the book, propose, check, and record the status, the trades worth more than 0.0001 of "
       "the account, their turnover, cost and tax; an infeasible account is recorded with its message and the run goes on.")
def register(s):
    compared(s, TX, CLOSES, REGISTER, "transactions, closes, securities, costs, register")


@check("A broken optimiser's proposals are rejected", category="edge", concept="se.assertions",
       feedback="Check every proposal against the mandate before accepting it (every rule, within 0.0002), and record a "
       "proposal that breaks it as 'rejected' with a message: a run that accepts it would put a mandate breach in front "
       "of an adviser as advice.")
def rejected(s):
    def broken(book, mandate, securities, costs, prices):
        lots = book["lots"]
        values = (lots["quantity"] * prices[lots["ticker"]].to_numpy()).groupby(lots["ticker"]).sum() / book["value"]
        weights = pd.concat([values, pd.Series({"CASH": book["cash"] / book["value"]})])
        empty = pd.DataFrame(columns=["ticker", "side", "quantity", "value", "cost", "tax", "reason"])
        return {"trades": empty, "sales": pd.DataFrame(columns=["ticker", "acquired", "quantity"]), "weights": weights, "cost": 0.0, "tax": 0.0}
    subset = {k: REGISTER[k] for k in ("ACC0006", "ACC0013", "ACC0028")}
    saved = s.ns.get("propose_trades")
    s.ns["propose_trades"] = broken
    try:
        got = s.call("run_engine", TX, CLOSES, SEC, COSTS, subset)
    finally:
        s.ns["propose_trades"] = saved
    expect.true(isinstance(got, pd.DataFrame) and "status" in got.columns, f"`run_engine(...)` returned {short(got)}.")
    for account in ("ACC0006", "ACC0028"):
        expect.equal(got.loc[account, "status"], "rejected",
                     what=f"run_engine with an optimiser that ignores the mandate: status of {account}")
    expect.equal(got.loc["ACC0013", "status"], "none", what="run_engine with that optimiser: status of ACC0013 (already inside its mandate)")


@check("FINDINGS: what the run found", concept="opt.tax_aware",
       feedback="Count the statuses; convert each account's cost and tax at the last day's usd_per_unit (USD is 1) and add "
       "them up; the largest tax is the account id with the largest tax in USD.")
def findings(s):
    found = s.findings(FIELDS)
    statuses, cost_tax, taxes = {}, 0.0, {}
    for account, mandate in REGISTER.items():
        status, best, V, currency = reference(TX, account, CLOSES, mandate)
        statuses[account] = status
        cost_tax += best * RATE[currency]
    expect.equal(int(found["accounts_trading"]), sum(v == "trades" for v in statuses.values()), what='FINDINGS["accounts_trading"]')
    expect.equal(int(found["accounts_infeasible"]), sum(v == "infeasible" for v in statuses.values()), what='FINDINGS["accounts_infeasible"]')
    expect.close(found["total_cost_usd"] + found["total_tax_usd"], cost_tax, rel=1e-4,
                 what='FINDINGS["total_cost_usd"] + FINDINGS["total_tax_usd"]')
    expect.true(found["total_tax_usd"] > 5 * found["total_cost_usd"] > 0,
                "The tax should be several times the spreads and commission across the register; check the conversion to USD.")
    own = s.call("run_engine", TX, CLOSES, SEC, COSTS, REGISTER)
    usd_tax = own["tax"] * own["currency"].map(RATE)
    expect.close(found["total_tax_usd"], float(usd_tax.sum()), rel=1e-6, what='FINDINGS["total_tax_usd"] (from your own run)')
    expect.equal(found["largest_tax"], usd_tax.idxmax(), what='FINDINGS["largest_tax"]')


@check("report.md: four sections and its figures", category="quality", concept="opt.mandate_constraints",
       feedback="Write report.md from your computed values, with sections Summary, Accounts, Method and Limitations, stating "
       "the accounts trading and the total cost and tax in USD.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Summary", "Accounts", "Method", "Limitations"], min_words=30)
    s.expect_figures_reported({"the accounts trading": found["accounts_trading"], "the total cost in USD": found["total_cost_usd"],
                               "the total tax in USD": found["total_tax_usd"]}, rel=1e-4)


@check("The register is left unchanged", category="quality", concept="se.assertions",
       feedback="Never edit the register or the tables you are given.")
def no_mutation(s):
    subset = json.loads(json.dumps({k: REGISTER[k] for k in ("ACC0006", "ACC0009", "ACC0068")}))
    s.expect_no_mutation("run_engine", TX.copy(), CLOSES.copy(), SEC.copy(), COSTS.copy(), subset)


@check("Hidden check", hidden=True, category="numerical", concept="opt.rebalancing_simulation",
       feedback="A hidden run a month earlier, at the closes of 2026-09-30, with a changed register (tighter cash ranges and "
       "position caps, and one more exclusion). Every account's status and cheapest total must follow from its own book "
       "and mandate on that day.")
def hidden_run(s):
    prices = _closes.loc["2026-09-30"]
    tx = TX[TX["date"] <= "2026-09-30"]
    changed = {}
    for account in sorted(REGISTER)[::4]:
        m = json.loads(json.dumps(REGISTER[account]))
        m["max_position"] = round(m.get("max_position", 1.0) - 0.03, 2)
        m["cash"] = [m["cash"][0] + 0.005, m["cash"][1] - 0.01]
        changed[account] = m
    changed[sorted(REGISTER)[0]]["exclude"] = ["ALD"]
    compared(s, tx, prices, changed, "hidden run")


@check("Hidden check", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="A hidden register in which some accounts follow a target with a band, some carry a beta band, and one has a "
       "mandate it cannot meet. Each status must follow from that account's own rules, an infeasible account must say why, "
       "and the run must finish every account.")
def hidden_mixed(s):
    target = REGISTER["ACC0068"]["target"]
    changed = {"ACC0013": dict(REGISTER["ACC0013"], target=target, band=0.06),
               "ACC0020": dict(REGISTER["ACC0020"], beta=[0.85, 0.95]),
               "ACC0045": dict(REGISTER["ACC0045"], max_position=0.08),
               "ACC0063": dict(REGISTER["ACC0063"], cash=[0.03, 0.04], max_turnover=0.05),
               "ACC0071": dict(REGISTER["ACC0071"], exclude=["ABE", "WRH"], tax_rate=0.0)}
    compared(s, TX, CLOSES, changed, "hidden register")
