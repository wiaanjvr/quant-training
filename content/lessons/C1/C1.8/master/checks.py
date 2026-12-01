import csv

from qcheck import check, expect


def files():
    with open("commodities.csv", newline="", encoding="utf-8") as handle:
        gold = {r["date"]: float(r["price_usd"]) for r in csv.DictReader(handle) if r["commodity"] == "gold"}
    with open("fx_rates.csv", newline="", encoding="utf-8") as handle:
        gbp = {r["date"]: float(r["usd_per_unit"]) for r in csv.DictReader(handle) if r["currency"] == "GBP"}
    return gold, gbp


def reference(start, end, contracts, initial=12_000.0, maintenance=10_800.0, size=100):
    """Track the cumulative price change instead of a running equity: equity = deposit + paid in + gains."""
    gold, gbp = files()
    days = [d for d in sorted(gold) if start <= d <= end]
    n = abs(contracts)
    paid_in, calls = 0.0, []
    for d in days[1:]:
        gains = (gold[d] - gold[days[0]]) * size * contracts
        equity = initial * n + paid_in + gains
        if equity < maintenance * n:
            call = initial * n - equity
            paid_in += call
            calls.append((d, call, call / gbp[d]))
    pnl = (gold[days[-1]] - gold[days[0]]) * size * contracts
    return {"calls": calls, "called_usd": sum(c[1] for c in calls), "called_gbp": sum(c[2] for c in calls),
            "equity": initial * n + paid_in + pnl, "pnl": pnl, "notional": gold[days[0]] * size * n,
            "leverage": gold[days[0]] * size / initial, "gold_return": gold[days[-1]] / gold[days[0]] - 1,
            "loss_on_deposit": pnl / (initial * n)}


def run(s, start="2025-09-08", end="2026-01-02", contracts=3, **kwargs):
    gold = s.call("load_gold", "commodities.csv")
    gbp = s.call("load_usd_per_gbp", "fx_rates.csv")
    return s.call("margin_account", gold, gbp, start, end, contracts, **kwargs)


def same_calls(got, want, what, pounds=True):
    expect.equal([c[0] for c in got["calls"]], [c[0] for c in want["calls"]], what=f"the dates of {what}")
    for g, w in zip(got["calls"], want["calls"]):
        expect.close(g[1], w[1], kind="money", what=f"the USD call on {w[0]}")
        if pounds:
            expect.close(g[2], w[2], kind="money", what=f"the GBP cost of the call on {w[0]}")


@check("The autumn of 2025: nine margin calls, on the right days", concept="fin.leverage_margin",
       feedback="Each day, add the price change times size times contracts to the equity. A call happens only when the equity is below the maintenance margin, and tops it up to the initial margin, not to the maintenance level.")
def calls(s):
    got, want = run(s), reference("2025-09-08", "2026-01-02", 3)
    same_calls(got, want, "the margin calls", pounds=False)


@check("Calls in dollars and their cost in pounds", concept="fin.fx_quotes",
       feedback="A call in dollars costs dollars / (USD per pound) in pounds, at the rate on the day of the call.")
def totals(s):
    got, want = run(s), reference("2025-09-08", "2026-01-02", 3)
    _, gbp = files()
    for day, usd, pounds in got["calls"]:
        expect.close(pounds, usd / gbp[day], kind="money", what=f"the GBP cost of your USD {usd:,.2f} call on {day}")
    expect.close(got["called_usd"], want["called_usd"], kind="money", what="report['called_usd']")
    expect.close(got["called_gbp"], want["called_gbp"], kind="money", what="report['called_gbp']")


@check("Profit and loss reconcile with the account", concept="fin.leverage_margin",
       feedback="Final equity must equal the initial deposit, plus every call paid in, plus the position's profit or loss. The profit or loss is the price change over the window times size times contracts.")
def reconcile(s):
    got, want = run(s), reference("2025-09-08", "2026-01-02", 3)
    expect.close(got["pnl"], want["pnl"], kind="money", what="report['pnl']")
    expect.close(got["equity"], want["equity"], kind="money", what="report['equity']")
    expect.close(got["equity"], 36_000.0 + got["called_usd"] + got["pnl"], kind="money", what="equity - (deposit + calls + pnl)")


@check("Notional, leverage and the loss on the deposit", concept="fin.leverage_margin",
       feedback="Notional is the gold controlled on the start date: price x size x number of contracts. Leverage is notional over the initial deposit; the loss on the deposit is the profit or loss over the deposit.")
def leverage(s):
    got, want = run(s), reference("2025-09-08", "2026-01-02", 3)
    for key in ("notional", "leverage", "gold_return", "loss_on_deposit"):
        expect.close(got[key], want[key], kind="closed_form", what=f"report['{key}']")


@check("A rising window: no calls, and gains stay in the account", category="edge", concept="fin.leverage_margin",
       feedback="When gold rises, a long account's equity grows past the initial margin. Nothing is called and nothing is withdrawn.")
def rising(s):
    got, want = run(s, "2025-05-13", "2025-09-08", 2), reference("2025-05-13", "2025-09-08", 2)
    expect.equal(got["calls"], [], what="the calls in a rising window")
    expect.close(got["equity"], want["equity"], kind="money", what="the final equity in a rising window")


@check("The margins are parameters", category="edge", concept="py.default_args")
def parameters(s):
    got = run(s, initial=20_000.0, maintenance=15_000.0)
    want = reference("2025-09-08", "2026-01-02", 3, initial=20_000.0, maintenance=15_000.0)
    same_calls(got, want, "the calls with wider margins", pounds=False)


@check("The inputs are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    gold = s.call("load_gold", "commodities.csv")
    gbp = s.call("load_usd_per_gbp", "fx_rates.csv")
    s.expect_no_mutation("margin_account", gold, gbp, "2025-09-08", "2026-01-02", 3)


@check("Hidden check", hidden=True, concept="fin.derivative_payoffs",
       feedback="A short position over a window when gold rose: a short loses when the price rises. Gains and losses carry the sign of the position, while the margins are per contract held, whichever the direction.")
def hidden_short(s):
    got, want = run(s, "2025-05-13", "2025-09-08", -2), reference("2025-05-13", "2025-09-08", -2)
    same_calls(got, want, "the short position's calls")
    expect.close(got["pnl"], want["pnl"], kind="money", what="the short position's pnl")
    expect.close(got["notional"], want["notional"], kind="money", what="the short position's notional")


@check("Hidden check", hidden=True, category="edge", concept="fin.leverage_margin",
       feedback="A longer window with a different number of contracts and a sharp fall: many calls, some on consecutive days. Every call restores the initial margin on the day it is made, and the next day starts from there.")
def hidden_long_fall(s):
    got, want = run(s, "2024-04-25", "2024-10-18", 5), reference("2024-04-25", "2024-10-18", 5)
    same_calls(got, want, "the calls")
    expect.close(got["called_gbp"], want["called_gbp"], kind="money", what="the pounds paid in")
