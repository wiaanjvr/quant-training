import json

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from qcheck import check, expect, short

TX = pd.read_csv("transactions.csv")
CLOSES = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close").iloc[-1]
SEC = pd.read_csv("securities.csv").set_index("ticker")
COSTS = pd.read_csv("cost_model.csv").set_index("ticker")["spread_bps"] / 2 / 1e4 + 0.0010
with open("mandates.json", encoding="utf-8") as _handle:
    REGISTER = json.load(_handle)
FEAS = 2e-4       # rules and consistency, as a share of V
OPT = 2e-6        # the total above the cheapest proposal, as a share of V
BIG = 1e-4        # moves smaller than this share of V are solver noise
SELLS = {"exclude", "max_position", "max_sector", "beta_ceiling", "band", "cash_floor"}
BUYS = {"band", "beta_floor", "cash_ceiling"}


def fifo(transactions, account):
    rows = transactions[transactions["account_id"] == account]
    queues = {}
    for _, row in rows.iterrows():
        if row["type"] == "BUY":
            queues.setdefault(row["ticker"], []).append([row["date"], float(row["quantity"]), float(row["price"])])
        elif row["type"] == "SELL":
            left = float(row["quantity"])
            while left > 1e-9:
                take = min(left, queues[row["ticker"]][0][1])
                queues[row["ticker"]][0][1] -= take
                left -= take
                if queues[row["ticker"]][0][1] <= 1e-9:
                    queues[row["ticker"]].pop(0)
    lots = pd.DataFrame([(t, d, q, c) for t in sorted(queues) for d, q, c in queues[t] if q > 1e-9],
                        columns=["ticker", "acquired", "quantity", "cost"]).sort_values(["ticker", "acquired"]).reset_index(drop=True)
    cash = float(rows["amount"].sum())
    value = float((lots["quantity"] * CLOSES[lots["ticker"]].to_numpy()).sum() + cash)
    return {"account": account, "currency": rows["currency"].iloc[0], "lots": lots, "cash": cash,
            "prices": CLOSES.reindex(sorted(set(lots["ticker"]))), "value": value}


def model(book, mandate, prices, sec, costs):
    """The engine's linear programme, built independently: minimise V (c'b + (c_lot + rate gain)'s) over buys b and lot
    sales s, as weights of V, subject to the mandate after trading. Returns the pieces the checks need."""
    lots = book["lots"].reset_index(drop=True)
    target = mandate.get("target", {})
    U = sorted(set(lots["ticker"]) | set(target))
    n, L, V = len(U), len(lots), book["value"]
    lp = prices.reindex(lots["ticker"]).to_numpy(float)
    lw = lots["quantity"].to_numpy(float) * lp / V
    owner = np.array([U.index(t) for t in lots["ticker"]], dtype=int)
    M = np.zeros((n, L))
    M[owner, np.arange(L)] = 1.0
    c = costs.reindex(U).to_numpy(float)
    gain = np.maximum(0.0, 1 - lots["cost"].to_numpy(float) / lp)
    return {"U": U, "V": V, "lw": lw, "owner": owner, "M": M, "w0": M @ lw, "c0": book["cash"] / V, "c": c, "gain": gain,
            "rate": mandate.get("tax_rate", 0.0), "lots": lots, "lp": lp, "sector": sec.loc[U, "sector"], "beta": sec.loc[U, "beta"].to_numpy(float)}


def cheapest(book, mandate, prices, sec, costs):
    m = model(book, mandate, prices, sec, costs)
    U, n, M, w0, c0, c = m["U"], len(m["U"]), m["M"], m["w0"], m["c0"], m["c"]
    ex = set(mandate.get("exclude", []))
    G, h = [], []

    def le(row, value):
        G.append(row)
        h.append(value)
    wrow = [np.r_[np.eye(n)[i], -M[i]] for i in range(n)]
    for i, t in enumerate(U):
        le(wrow[i], (0.0 if t in ex else mandate.get("max_position", 1.0)) - w0[i])
        if "target" in mandate:
            le(wrow[i], mandate["target"].get(t, 0.0) + mandate["band"] - w0[i])
            le(-wrow[i], -(mandate["target"].get(t, 0.0) - mandate["band"] - w0[i]))
    if "max_sector" in mandate:
        for k in sorted(set(m["sector"])):
            mask = (m["sector"] == k).to_numpy(float)
            le(sum(mask[i] * wrow[i] for i in range(n)), mandate["max_sector"] - mask @ w0)
    if "beta" in mandate:
        brow = sum(m["beta"][i] * wrow[i] for i in range(n))
        le(brow, mandate["beta"][1] - m["beta"] @ w0)
        le(-brow, -(mandate["beta"][0] - m["beta"] @ w0))
    if "cash" in mandate:
        crow = np.r_[-(1 + c), 1 - c[m["owner"]]]
        le(crow, mandate["cash"][1] - c0)
        le(-crow, -(mandate["cash"][0] - c0))
    if "max_turnover" in mandate:
        le(np.ones(n + len(m["lw"])), mandate["max_turnover"])
    bounds = [(0.0, 0.0 if t in ex else None) for t in U] + [(0.0, x) for x in m["lw"]]
    res = linprog(m["V"] * np.r_[c, c[m["owner"]] + m["rate"] * m["gain"]], A_ub=np.array(G), b_ub=np.array(h), bounds=bounds, method="highs")
    return None if res.status == 2 else float(res.fun)


def judged(s, book, mandate, label, prices=CLOSES, sec=SEC, costs=COSTS):
    got = s.call("propose_trades", book, mandate, sec, costs, prices)
    expect.true(isinstance(got, dict) and {"trades", "sales", "weights", "cost", "tax"} <= set(got),
                f"`propose_trades({label})` should return a dict with trades, sales, weights, cost and tax; it returned {short(got)}.")
    m = model(book, mandate, prices, sec, costs)
    U, V, w0, c0 = m["U"], m["V"], m["w0"], m["c0"]
    weights = got["weights"]
    expect.true(isinstance(weights, pd.Series) and set(U) | {"CASH"} <= set(weights.index),
                f"`propose_trades({label})['weights']` should be a Series over the shares the engine may trade ({', '.join(U)}) "
                f"and 'CASH'; it is {short(weights)}.")
    w = weights.reindex(U).to_numpy(float)
    cash = float(weights["CASH"])
    # the mandate after trading
    broken = []
    ex = set(mandate.get("exclude", []))
    for i, t in enumerate(U):
        cap = 0.0 if t in ex else mandate.get("max_position", 1.0)
        if w[i] > cap + FEAS or w[i] < -FEAS:
            broken.append(f"{t} at {w[i]:.4f}")
        if "target" in mandate and abs(w[i] - mandate["target"].get(t, 0.0)) > mandate["band"] + FEAS:
            broken.append(f"{t} outside its band")
    if "max_sector" in mandate:
        for k in set(m["sector"]):
            total = w[(m["sector"] == k).to_numpy()].sum()
            if total > mandate["max_sector"] + FEAS:
                broken.append(f"{k} at {total:.4f}")
    if "beta" in mandate and not mandate["beta"][0] - FEAS <= m["beta"] @ w <= mandate["beta"][1] + FEAS:
        broken.append(f"beta at {m['beta'] @ w:.4f}")
    if "cash" in mandate and not mandate["cash"][0] - FEAS <= cash <= mandate["cash"][1] + FEAS:
        broken.append(f"cash at {cash:.4f}")
    if "max_turnover" in mandate and np.abs(w - w0).sum() > mandate["max_turnover"] + FEAS:
        broken.append(f"turnover {np.abs(w - w0).sum():.4f} above {mandate['max_turnover']}")
    expect.true(not broken, f"`propose_trades({label})` leaves the account outside its mandate: {'; '.join(broken)}.")
    # the trades table
    trades = got["trades"]
    expect.true(isinstance(trades, pd.DataFrame) and {"ticker", "side", "quantity", "value", "cost", "tax", "reason"} <= set(trades.columns),
                f"`propose_trades({label})['trades']` should be a DataFrame with ticker, side, quantity, value, cost, tax and reason; it is {short(trades)}.")
    by = {row.ticker: row for row in trades.itertuples()}
    for i, t in enumerate(U):
        move = w[i] - w0[i]
        if abs(move) > BIG:
            expect.true(t in by, f"`propose_trades({label})`: {t}'s weight moves by {move:+.4f} but the trades table has no row for it.")
            row = by[t]
            expect.true(row.side == ("buy" if move > 0 else "sell") and abs(float(row.value) / V - abs(move)) <= FEAS,
                        f"`propose_trades({label})`: the {t} row ({row.side}, {float(row.value):,.2f}) does not match its weight change "
                        f"({move:+.5f} of {V:,.0f}).")
            expect.close(float(row.quantity), abs(move) * V / float(prices[t]), rel=1e-3, tol=FEAS * V / float(prices[t]),
                         what=f"propose_trades({label}) {t} quantity")
    spent = sum((1 if r.side == "buy" else -1) * float(r.value) for r in trades.itertuples())
    expect.true(abs(cash - (c0 - (spent + float(trades["cost"].sum())) / V)) <= FEAS,
                f"`propose_trades({label})`: cash after trading should be (cash + sales - purchases - costs) / V; it is {cash:.5f}.")
    for r in trades.itertuples():
        expect.close(float(r.cost), float(m["c"][U.index(r.ticker)]) * float(r.value), rel=1e-6, tol=1.0, what=f"propose_trades({label}) {r.ticker} cost")
    # sales against lots, and the tax they realise
    sales = got["sales"]
    expect.true(isinstance(sales, pd.DataFrame) and {"ticker", "acquired", "quantity"} <= set(sales.columns),
                f"`propose_trades({label})['sales']` should be a DataFrame with ticker, acquired and quantity; it is {short(sales)}.")
    lots = m["lots"]
    key = {(t, str(a)[:10]): k for k, (t, a) in enumerate(zip(lots["ticker"], lots["acquired"]))}
    sold = np.zeros(len(lots))
    for r in sales.itertuples():
        k = key.get((r.ticker, str(r.acquired)[:10]))
        expect.true(k is not None, f"`propose_trades({label})['sales']` sells from a lot the account does not hold: {r.ticker} {r.acquired}.")
        sold[k] += float(r.quantity)
    expect.true(sold.min() >= -1e-9 and ((sold - lots["quantity"].to_numpy(float)) * m["lp"]).max() <= FEAS * V,
                f"`propose_trades({label})['sales']` sells more of a lot than it holds.")
    per_share = m["M"] @ (sold * m["lp"]) / V
    expect.true(np.abs(per_share - np.maximum(w0 - w, 0)).max() <= FEAS,
                f"`propose_trades({label})`: the lots sold do not add up to each share's sale.")
    tax = m["rate"] * float(np.sum(np.maximum(0.0, m["lp"] - lots["cost"].to_numpy(float)) * sold))
    expect.close(float(got["tax"]), tax, rel=1e-6, tol=1.0, what=f"propose_trades({label})['tax'] (from the lots you sold)")
    expect.close(float(got["cost"]), float(trades["cost"].sum()), rel=1e-9, tol=1e-6, what=f"propose_trades({label})['cost']")
    # cheapest
    best = cheapest(book, mandate, prices, sec, costs)
    total = float(got["cost"]) + tax
    expect.true(total <= best + OPT * V, f"`propose_trades({label})`: costs and tax of {total:,.2f}, but a proposal meeting the "
                f"mandate costs {best:,.2f}. Trade each share only as far as its rule requires, and sell the lots that cost least in tax.")
    # reasons
    binding = {t: set() for t in U}
    for i, t in enumerate(U):
        if t in ex:
            binding[t].add("exclude")
        if "max_position" in mandate and w[i] >= mandate["max_position"] - FEAS:
            binding[t].add("max_position")
        if "target" in mandate and abs(w[i] - mandate["target"].get(t, 0.0)) >= mandate["band"] - FEAS:
            binding[t].add("band")
        if "max_sector" in mandate and w[(m["sector"] == m["sector"][t]).to_numpy()].sum() >= mandate["max_sector"] - FEAS:
            binding[t].add("max_sector")
        if "beta" in mandate and m["beta"] @ w >= mandate["beta"][1] - FEAS:
            binding[t].add("beta_ceiling")
        if "beta" in mandate and m["beta"] @ w <= mandate["beta"][0] + FEAS:
            binding[t].add("beta_floor")
        if "cash" in mandate and cash <= mandate["cash"][0] + FEAS:
            binding[t].add("cash_floor")
        if "cash" in mandate and cash >= mandate["cash"][1] - FEAS:
            binding[t].add("cash_ceiling")
    for r in trades.itertuples():
        if float(r.value) > BIG * V:
            valid = binding.get(r.ticker, set()) & (SELLS if r.side == "sell" else BUYS)
            expect.true(r.reason in valid, f"`propose_trades({label})`: the {r.side} of {r.ticker} gives the reason {r.reason!r}, "
                        f"but the rules it can restore that bind after trading are {sorted(valid) or 'none'}.")
    return got


@check("The Bekker Family Trust (ACC0006, rand)", concept="opt.mandate_constraints",
       feedback="Every rule is a linear constraint on the buys and the lot sales; minimise spreads, commission and tax; report "
       "every trade with the rule it restores.")
def bekker(s):
    judged(s, fifo(TX, "ACC0006"), REGISTER["ACC0006"], "book of ACC0006, its mandate, ...")


@check("The Nakamura Family Trust (ACC0028, euro)", concept="opt.tax_aware",
       feedback="Each lot is its own sale with its own tax: the cheapest proposal sells the lots with the smallest gain per unit "
       "first, and only as much as the binding rule requires.")
def nakamura(s):
    judged(s, fifo(TX, "ACC0028"), REGISTER["ACC0028"], "book of ACC0028, its mandate, ...")


@check("The Haddad Family's account against the committee's target", concept="opt.no_trade_region",
       feedback="With a target and a band, every share the engine may trade must end within the band of its target, a share "
       "the target leaves out having target zero; the cheapest proposal trades each only to the edge of its band.")
def haddad(s):
    judged(s, fifo(TX, "ACC0068"), REGISTER["ACC0068"], "book of ACC0068, its mandate, ...")


@check("An account inside its mandate trades nothing", category="edge", concept="opt.cost_aware_objective",
       feedback="When no rule is broken the cheapest proposal is no trade at all: return an empty trades table with its columns.")
def no_trades(s):
    got = judged(s, fifo(TX, "ACC0013"), REGISTER["ACC0013"], "book of ACC0013, its mandate, ...")
    big = got["trades"][got["trades"]["value"].astype(float) > BIG * fifo(TX, "ACC0013")["value"]]
    expect.true(len(big) == 0, f"ACC0013 is inside its mandate, but the proposal trades {list(big['ticker'])}.")


@check("A mandate no trades can meet", category="edge", concept="opt.infeasibility",
       feedback="The Vale Charitable Foundation must sell its excluded share, may not buy a new one, and four shares capped at "
       "20% cannot hold the account with cash below 8%. Raise ValueError beginning \"infeasible\".")
def infeasible(s):
    err = expect.raises(ValueError, s.fn("propose_trades"), fifo(TX, "ACC0009"), REGISTER["ACC0009"], SEC, COSTS, CLOSES,
                        what="propose_trades(book of ACC0009, its mandate, ...)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("The book and the mandate are left unchanged", category="quality", concept="se.assertions",
       feedback="Work on copies: never edit the caller's book, lots, mandate or tables.")
def no_mutation(s):
    book = fifo(TX, "ACC0006")
    s.expect_no_mutation("propose_trades", book, json.loads(json.dumps(REGISTER["ACC0006"])), SEC.copy(), COSTS.copy(), CLOSES.copy())


def synthetic(seed, beta=None, target=None, cash=None, exclude=None, max_turnover=None):
    rng = np.random.default_rng(seed)
    names = ["SA", "SB", "SC", "SD", "SE", "SF"]
    prices = pd.Series(rng.uniform(20, 120, 6).round(2), index=names)
    sec = pd.DataFrame({"sector": ["One", "One", "Two", "Two", "Three", "Three"], "beta": rng.uniform(0.5, 1.5, 6).round(2)}, index=names)
    rows = []
    for i, t in enumerate(names[:5]):
        for k in range(2 + i % 2):
            rows.append((t, f"202{3 + k}-0{k + 3}-1{i}", int(rng.integers(500, 3000)), round(float(prices[t] * rng.uniform(0.6, 1.4)), 2)))
    lots = pd.DataFrame(rows, columns=["ticker", "acquired", "quantity", "cost"])
    invested = float((lots["quantity"] * prices[lots["ticker"]].to_numpy()).sum())
    c = invested * (0.03 if cash is None else cash)
    book = {"account": "S1", "currency": "GBP", "lots": lots, "cash": c, "prices": prices.reindex(sorted(set(lots["ticker"]))), "value": invested + c}
    mandate = {"max_position": 0.30, "max_sector": 0.50, "cash": [0.01, 0.05], "tax_rate": 0.25}
    if beta:
        mandate["beta"] = beta
    if target:
        mandate["target"], mandate["band"] = target, 0.04
    if exclude:
        mandate["exclude"] = exclude
    if max_turnover is not None:
        mandate["max_turnover"] = max_turnover
    costs = pd.Series(rng.uniform(0.0008, 0.003, 6), index=names)
    return book, mandate, prices, sec, costs


@check("Hidden check", hidden=True, category="numerical", concept="opt.tax_aware",
       feedback="A hidden sterling account with a beta band, an exclusion and lots at gains and losses. Every rule must hold, "
       "the cheapest lots must be sold, and each trade must name a rule it restores.")
def hidden_beta(s):
    book, mandate, prices, sec, costs = synthetic(20261215, beta=[1.05, 1.15], exclude=["SB"])
    judged(s, book, mandate, "hidden account", prices=prices, sec=sec, costs=costs)


@check("Hidden check", hidden=True, category="edge", concept="opt.no_trade_region",
       feedback="A hidden account with a target that names a share it does not hold and cash below its floor: the engine may "
       "buy the target's share, must raise cash, and trades each share only to the edge of its band.")
def hidden_target(s):
    book, mandate, prices, sec, costs = synthetic(20261216, target={"SA": 0.22, "SC": 0.22, "SD": 0.22, "SF": 0.28}, cash=0.002)
    judged(s, book, mandate, "hidden account", prices=prices, sec=sec, costs=costs)


@check("Hidden check", hidden=True, category="edge", concept="opt.infeasibility",
       feedback="A hidden account whose target asks for more of a share than its position cap allows: the mandate conflicts "
       "with itself. Raise ValueError beginning \"infeasible\".")
def hidden_conflict(s):
    book, mandate, prices, sec, costs = synthetic(20261217, target={"SA": 0.45, "SB": 0.25, "SC": 0.27})
    err = expect.raises(ValueError, s.fn("propose_trades"), book, mandate, sec, costs, prices, what="propose_trades(hidden account)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Hidden check", hidden=True, category="edge", concept="opt.turnover_constraint",
       feedback="A hidden account whose turnover limit is smaller than the trades its other rules force (an excluded holding "
       "must be sold and the cash reinvested): no proposal meets the whole mandate. Raise ValueError beginning \"infeasible\".")
def hidden_turnover(s):
    book, mandate, prices, sec, costs = synthetic(20261215, beta=[1.05, 1.15], exclude=["SB"], max_turnover=0.25)
    err = expect.raises(ValueError, s.fn("propose_trades"), book, mandate, sec, costs, prices, what="propose_trades(hidden account)")
    expect.true(str(err).lower().startswith("infeasible"), f"The ValueError's message should begin \"infeasible\"; it is {str(err)!r}.")


@check("Hidden check", hidden=True, category="numerical", concept="opt.turnover_constraint",
       feedback="A hidden account whose turnover limit leaves only a little room above the trades its rules force: buys and "
       "sales together, as a share of the account, must stay within it, and the proposal must still be the cheapest.")
def hidden_turnover_tight(s):
    book, mandate, prices, sec, costs = synthetic(20261215, beta=[1.05, 1.15], exclude=["SB"], max_turnover=0.53)
    judged(s, book, mandate, "hidden account", prices=prices, sec=sec, costs=costs)
