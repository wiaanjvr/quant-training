import csv
import math
from datetime import date

from qcheck import check, expect

BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
VDM = {"2024-12-31": 2_750_000, "2025-03-31": 2_662_000, "2025-06-30": 2_834_000,
       "2025-09-30": 2_915_500, "2025-12-31": 2_970_000}


def files():
    with open("fx_rates.csv", newline="", encoding="utf-8") as handle:
        fx = {(r["date"], r["currency"]): float(r["usd_per_unit"]) for r in csv.DictReader(handle)}
    with open("yield_curves.csv", newline="", encoding="utf-8") as handle:
        yc = {(r["date"], r["currency"]): float(r["yield"]) for r in csv.DictReader(handle) if r["tenor"] == "3M"}
    return fx, yc


def reference(values, foreign, base):
    """Value everything in money: rand (or base) held, plus the forward's settlement, then returns of money."""
    fx, yc = files()
    usd = lambda d, c: 1.0 if c == "USD" else fx[(d, c)]
    dates = sorted(values)
    out, log_u, log_h = [], 0.0, 0.0
    for a, b in zip(dates, dates[1:]):
        days = (date.fromisoformat(b) - date.fromisoformat(a)).days
        s0 = usd(a, foreign) / usd(a, base)
        s1 = usd(b, foreign) / usd(b, base)
        # Parity as a round trip: 1 foreign deposited grows to g_f; converted and deposited in base it grows to s0 * g_b.
        g_f = 1 + yc[(a, foreign)] * days / BASIS[foreign]
        g_b = 1 + yc[(a, base)] * days / BASIS[base]
        f = s0 * g_b / g_f
        money0 = values[a] * s0
        money1 = values[b] * s1 + values[a] * f - values[a] * s1
        u = values[b] * s1 / money0 - 1
        h = money1 / money0 - 1
        out.append({"start": a, "end": b, "spot_start": s0, "spot_end": s1, "forward": f, "unhedged": u, "hedged": h})
        log_u += math.log1p(u)
        log_h += math.log1p(h)
    first, last = dates[0], dates[-1]
    currency = (usd(last, foreign) / usd(last, base)) / (usd(first, foreign) / usd(first, base)) - 1
    return {"periods": out, "local": values[last] / values[first] - 1, "currency": currency,
            "unhedged": math.expm1(log_u), "hedged": math.expm1(log_h)}


def run(s, values, foreign, base):
    rates = s.call("load_rates", "fx_rates.csv")
    curves = s.call("load_curves", "yield_curves.csv")
    return s.call("hedge_report", dict(values), foreign, base, rates, curves)


@check("Four quarters, in date order", concept="py.dicts",
       feedback="One period per pair of consecutive dates, sorted by date, each with the seven keys in the brief.")
def periods(s):
    report = run(s, VDM, "USD", "ZAR")
    expect.true(isinstance(report, dict) and "periods" in report, "`hedge_report(...)` should return a dict with a 'periods' list.")
    got = [(p["start"], p["end"]) for p in report["periods"]]
    dates = sorted(VDM)
    expect.equal(got, list(zip(dates, dates[1:])), what="the (start, end) of each period")


@check("Spots are rand per dollar, and forwards follow covered interest parity", concept="fin.fx_hedging_intro",
       feedback="Spot is the price of one dollar in rand (the inverse of the file's rand rate). The forward grows it at the rand yield on ACT/365 and shrinks it at the dollar yield on ACT/360, using the yields on the hedge date.")
def forwards(s):
    report, expected = run(s, VDM, "USD", "ZAR"), reference(VDM, "USD", "ZAR")
    for got, want in zip(report["periods"], expected["periods"]):
        expect.close(got["spot_start"], want["spot_start"], kind="closed_form", what=f"the spot on {want['start']}")
        expect.close(got["forward"], want["forward"], kind="closed_form", what=f"the forward agreed on {want['start']}")


@check("Unhedged quarterly returns in rand", concept="fin.fx_return",
       feedback="Unhedged, the quarter's rand return is the account's end value at the end spot over its start value at the start spot, minus one.")
def unhedged(s):
    report, expected = run(s, VDM, "USD", "ZAR"), reference(VDM, "USD", "ZAR")
    for got, want in zip(report["periods"], expected["periods"]):
        expect.close(got["unhedged"], want["unhedged"], kind="closed_form", what=f"the unhedged return to {want['end']}")


@check("Hedged quarterly returns in rand", concept="fin.fx_hedging_intro",
       feedback="The forward is on the starting value: at the end the family holds V1 x S1 in rand plus V0 x (F - S1) from the forward, all over V0 x S0.")
def hedged(s):
    report, expected = run(s, VDM, "USD", "ZAR"), reference(VDM, "USD", "ZAR")
    for got, want in zip(report["periods"], expected["periods"]):
        expect.close(got["hedged"], want["hedged"], kind="closed_form", what=f"the hedged return to {want['end']}")


@check("The year: local, currency and unhedged returns", concept="fin.fx_return",
       feedback="Chain-linking the unhedged quarters must give the same answer as converting the first and last values directly; the currency return is the change in rand per dollar over the year.")
def year_unhedged(s):
    report, expected = run(s, VDM, "USD", "ZAR"), reference(VDM, "USD", "ZAR")
    expect.close(report["local"], 0.08, kind="closed_form", what="report['local']")
    expect.close(report["currency"], expected["currency"], kind="closed_form", what="report['currency']")
    expect.close(report["unhedged"], expected["unhedged"], kind="closed_form", what="report['unhedged']")


@check("The year hedged, chain-linked", concept="fin.compounding",
       feedback="Multiply the four hedged growth factors (1 + r) and subtract one. Adding the quarterly returns ignores compounding.")
def year_hedged(s):
    report, expected = run(s, VDM, "USD", "ZAR"), reference(VDM, "USD", "ZAR")
    expect.close(report["hedged"], expected["hedged"], kind="closed_form", what="report['hedged']")


@check("The inputs are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    rates = s.call("load_rates", "fx_rates.csv")
    curves = s.call("load_curves", "yield_curves.csv")
    s.expect_no_mutation("hedge_report", dict(VDM), "USD", "ZAR", rates, curves)


EUR_FAMILY = {"2025-09-30": 421_000, "2025-03-31": 400_000, "2025-06-30": 412_000, "2025-12-31": 426_500}
DOLLAR_FAMILY = {"2025-06-30": 30_000_000, "2025-09-30": 30_900_000, "2025-12-31": 31_500_000}


@check("Hidden check", hidden=True, concept="fin.fx_quotes",
       feedback="A euro-based family with a sterling account, dates given out of order: neither currency is the dollar, so every spot is a cross rate, and the two yields sit on different day counts (euro ACT/360, sterling ACT/365). The base currency's yield goes on top.")
def hidden_cross(s):
    report, expected = run(s, EUR_FAMILY, "GBP", "EUR"), reference(EUR_FAMILY, "GBP", "EUR")
    for got, want in zip(report["periods"], expected["periods"]):
        expect.close(got["forward"], want["forward"], kind="closed_form", what=f"the hidden family's forward on {want['start']}")
        expect.close(got["hedged"], want["hedged"], kind="closed_form", what=f"the hidden family's hedged return to {want['end']}")
    expect.close(report["hedged"], expected["hedged"], kind="closed_form", what="the hidden family's hedged return over the span")


@check("Hidden check", hidden=True, category="edge", concept="fin.fx_hedging_intro",
       feedback="A dollar-based family hedging a rand account: the dollar has no row in the rate file and is always 1.0, and now the higher-yielding currency is the foreign one, so the forward sits below spot and the hedge costs the interest gap.")
def hidden_dollar_family(s):
    report, expected = run(s, DOLLAR_FAMILY, "ZAR", "USD"), reference(DOLLAR_FAMILY, "ZAR", "USD")
    for got, want in zip(report["periods"], expected["periods"]):
        expect.close(got["forward"], want["forward"], kind="closed_form", what=f"the hidden family's forward on {want['start']}")
    expect.close(report["unhedged"], expected["unhedged"], kind="closed_form", what="the hidden family's unhedged return")
    expect.close(report["hedged"], expected["hedged"], kind="closed_form", what="the hidden family's hedged return")
