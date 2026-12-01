import csv
from datetime import date

from qcheck import check, expect

ON = "2026-10-30"


def table(name):
    with open(name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def add_months(day, months):
    y, m = day.year, day.month + months
    while m < 1:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    return date(y, m, day.day)


def accrued(row, settle):
    """Walk coupon dates back from maturity until the one on or before settle; ACT/ACT inside the period."""
    f = int(row["coupons_per_year"])
    step = 12 // f
    s = date.fromisoformat(settle)
    nxt = date.fromisoformat(row["maturity_date"])
    while add_months(nxt, -step) > s:
        nxt = add_months(nxt, -step)
    last = add_months(nxt, -step)
    return 100 * float(row["coupon_rate"]) / f * (s - last).days / (nxt - last).days


def reference(holdings, private, on=ON, base="GBP"):
    close = {r["ticker"]: float(r["close"]) for r in table("prices.csv") if r["date"] == on}
    usd = {r["currency"]: float(r["usd_per_unit"]) for r in table("fx_rates.csv") if r["date"] == on}
    usd["USD"] = 1.0
    structure = {r["fund_id"]: r["structure"] for r in table("funds.csv")}
    fprice = {r["fund_id"]: (float(r["nav"]), r["market_price"]) for r in table("fund_prices.csv") if r["date"] == on}
    bonds = {r["bond_id"]: r for r in table("bonds.csv")}
    lines, stale = [], []
    for h in holdings:
        q, k, i = float(h["quantity"]), h["kind"], h["id"]
        if k == "share":
            local = q * close[i]
        elif k == "bond":
            local = q * (float(bonds[i]["clean_price"]) + accrued(bonds[i], on)) / 100
        elif k == "fund":
            nav, mp = fprice[i]
            local = q * (float(mp) if structure[i] != "open-ended fund" else nav)
        elif k == "cash":
            local = q
        else:
            dated = sorted((r for r in private if r["date"] <= on), key=lambda r: r["date"])[-1]
            local = float(dated["nav"])
            if dated["date"] != on:
                stale.append(i)
        lines.append({"id": i, "kind": k, "currency": h["currency"], "local": local,
                      "base": local * usd[h["currency"]] / usd[base]})
    by_kind, by_ccy = {}, {}
    for line in lines:
        by_kind[line["kind"]] = by_kind.get(line["kind"], 0.0) + line["base"]
        by_ccy[line["currency"]] = by_ccy.get(line["currency"], 0.0) + line["base"]
    return {"lines": lines, "by_kind": by_kind, "by_currency": by_ccy, "total": sum(l["base"] for l in lines), "stale": stale}


START = "2025-10-30"


def usd_rates(on):
    rates = {r["currency"]: float(r["usd_per_unit"]) for r in table("fx_rates.csv") if r["date"] == on}
    rates["USD"] = 1.0
    return rates


def typed_holdings():
    return [dict(h, quantity=float(h["quantity"])) for h in table("rademeyer_holdings.csv")]


def typed_private():
    return [{k: (v if k == "date" else float(v)) for k, v in r.items()} for r in table("fynbos_statement.csv")]


def typed_previous():
    return [dict(r, quantity=float(r["quantity"]), value=float(r["value"])) for r in table("previous_statement.csv")]


def typed_ledger():
    return [dict(r, amount=float(r["amount"])) for r in table("cash_ledger.csv")]


def ref_performance(previous, book, ledger, base="GBP", start=START, end=ON):
    """Money in base on each date; the constant-currency figure by revaluing the end at start rates."""
    r0, r1 = usd_rates(start), usd_rates(end)
    ccys = {r["currency"] for r in previous} | {l["currency"] for l in book["lines"]}
    out, s_tot, e_tot, c_tot = {}, 0.0, 0.0, 0.0
    for c in ccys:
        s_loc = sum(r["value"] for r in previous if r["currency"] == c)
        e_loc = sum(l["local"] for l in book["lines"] if l["currency"] == c)
        s_b, e_b = s_loc * r0[c] / r0[base], e_loc * r1[c] / r1[base]
        out[c] = {"start": s_b, "end": e_b, "local": e_loc / s_loc - 1,
                  "currency": (r1[c] / r1[base]) / (r0[c] / r0[base]) - 1, "base": e_b / s_b - 1}
        s_tot, e_tot, c_tot = s_tot + s_b, e_tot + e_b, c_tot + e_loc * r0[c] / r0[base]
    income = 0.0
    for row in ledger:
        if row["type"] in ("dividend", "coupon"):
            rd = usd_rates(row["date"])
            income += row["amount"] * rd[row["currency"]] / rd[base]
    total, constant = e_tot / s_tot - 1, c_tot / s_tot - 1
    return {"by_currency": out, "start": s_tot, "end": e_tot, "return": total, "constant_currency": constant,
            "currency_effect": (1 + total) / (1 + constant) - 1, "income": income}


def ref_fees(book, private, base="GBP", on=ON):
    charge = {r["fund_id"]: float(r["ongoing_charge"]) for r in table("funds.csv")}
    rates = usd_rates(on)
    items = {}
    for line in book["lines"]:
        if line["kind"] == "fund":
            items[line["id"]] = charge[line["id"]] * line["base"]
        elif line["kind"] == "private":
            st = max((r for r in private if r["date"] <= on), key=lambda r: r["date"])
            items[line["id"]] = st["management_fee"] * st["commitment"] * rates[line["currency"]] / rates[base]
    total = sum(items.values())
    return {"items": items, "total": total, "bps": total / book["total"] * 10_000}


def the_book(base="GBP"):
    return reference(typed_holdings(), typed_private(), base=base)


def run_performance(s, base="GBP", ledger=None):
    previous = s.call("load_statement", "previous_statement.csv")
    ledger = ledger if ledger is not None else s.call("load_ledger", "cash_ledger.csv")
    if base == "GBP":
        return s.call("performance", previous, the_book(), ledger)
    return s.call("performance", previous, the_book(base), ledger, base=base)


@check("The statement and the ledger load in the stated shapes", concept="py.dicts")
def loads(s):
    previous = s.call("load_statement", "previous_statement.csv")
    expect.equal(len(previous), 15, what="len(load_statement('previous_statement.csv'))")
    expect.is_type(previous[0]["value"], float, what="load_statement(...)[0]['value']")
    ledger = s.call("load_ledger", "cash_ledger.csv")
    expect.equal([r["type"] for r in ledger][:3], ["coupon", "fee", "coupon"], what="the first three ledger types")
    expect.is_type(ledger[1]["amount"], float, what="load_ledger(...)[1]['amount']")
    expect.close(ledger[1]["amount"], -19_750.0, kind="money", what="load_ledger(...)[1]['amount']")


@check("Each currency's return in its own currency", concept="fin.total_return",
       feedback="Add up each currency's values in the previous statement and in the book, in that currency, and take end over start minus one.")
def local_returns(s):
    got, want = run_performance(s), ref_performance(typed_previous(), the_book(), typed_ledger())
    for c, w in want["by_currency"].items():
        expect.close(got["by_currency"][c]["local"], w["local"], kind="closed_form", what=f"by_currency['{c}']['local']")


@check("Each currency against the pound, and its holdings' return in pounds", concept="fin.fx_return",
       feedback="A currency's own return is the change in the price of one unit of it in pounds; its holdings' return in pounds multiplies the two growth factors.")
def currency_returns(s):
    got, want = run_performance(s), ref_performance(typed_previous(), the_book(), typed_ledger())
    for c, w in want["by_currency"].items():
        expect.close(got["by_currency"][c]["currency"], w["currency"], kind="closed_form", what=f"by_currency['{c}']['currency']")
        expect.close(got["by_currency"][c]["base"], w["base"], kind="closed_form", what=f"by_currency['{c}']['base']")
        expect.close(got["by_currency"][c]["start"], w["start"], kind="money", what=f"by_currency['{c}']['start']")


@check("The family's return in pounds, income not counted twice", concept="fin.total_return",
       feedback="No money came in or went out, and the dividends and coupons are already in the cash. The return is the family's value on 30 October 2026 over its value a year earlier, both in pounds; adding the income again counts it twice.")
def total(s):
    got, want = run_performance(s), ref_performance(typed_previous(), the_book(), typed_ledger())
    expect.close(got["start"], want["start"], kind="money", what="performance(...)['start']")
    expect.close(got["end"], want["end"], kind="money", what="performance(...)['end']")
    expect.close(got["return"], want["return"], kind="closed_form", what="performance(...)['return']")


@check("Constant exchange rates and the currency effect", concept="fin.fx_return",
       feedback="Revalue every currency's end value at the start date's rate: that return has no currency in it. The currency effect is what links it to the total: (1 + total) / (1 + constant) - 1.")
def constant(s):
    got, want = run_performance(s), ref_performance(typed_previous(), the_book(), typed_ledger())
    expect.close(got["constant_currency"], want["constant_currency"], kind="closed_form", what="performance(...)['constant_currency']")
    expect.close(got["currency_effect"], want["currency_effect"], kind="closed_form", what="performance(...)['currency_effect']")


@check("The year's income in pounds, each payment at its own date's rate", concept="fin.corporate_actions",
       feedback="Only dividends and coupons are income; a capital call and a fee are not. Convert each payment at the rate on the day it was paid.")
def income(s):
    got, want = run_performance(s), ref_performance(typed_previous(), the_book(), typed_ledger())
    expect.close(got["income"], want["income"], kind="money", what="performance(...)['income']")


@check("Fund charges on their values in pounds", concept="fin.fees",
       feedback="Each fund's ongoing charge (funds.csv) times its value in pounds from the book.")
def fund_fees(s):
    got, want = s.call("fee_drag", the_book(), typed_private()), ref_fees(the_book(), typed_private())
    for ident in ("MWEI", "HAEF", "CPIT"):
        expect.close(got["items"][ident], want["items"][ident], kind="money", what=f"fee_drag(...)['items']['{ident}']")


@check("The private fund's fee is on the commitment, not the NAV", concept="fin.private_market_returns",
       feedback="Private equity managers charge their management fee on what was committed, called or not: 2% of ZAR 20 million, converted to pounds.")
def private_fee(s):
    got, want = s.call("fee_drag", the_book(), typed_private()), ref_fees(the_book(), typed_private())
    expect.close(got["items"]["FYNBOS2"], want["items"]["FYNBOS2"], kind="money", what="fee_drag(...)['items']['FYNBOS2']")
    expect.close(got["total"], want["total"], kind="money", what="fee_drag(...)['total']")
    expect.close(got["bps"], want["bps"], kind="closed_form", what="fee_drag(...)['bps']")


@check("Hidden check", hidden=True, concept="fin.fx_return",
       feedback="The same family reported in dollars instead of pounds: every currency's price, the constant-currency revaluation and the income must use the base you are given, at the right date's rates.")
def hidden_dollars(s):
    got = run_performance(s, base="USD")
    want = ref_performance(typed_previous(), the_book("USD"), typed_ledger(), base="USD")
    for key in ("return", "constant_currency", "currency_effect"):
        expect.close(got[key], want[key], kind="closed_form", what=f"the dollar report's {key}")
    expect.close(got["income"], want["income"], kind="money", what="the dollar report's income")
    expect.close(got["by_currency"]["GBP"]["currency"], want["by_currency"]["GBP"]["currency"], kind="closed_form", what="the pound's return in dollars")


@check("Hidden check", hidden=True, category="edge", concept="fin.total_return",
       feedback="A ledger with other kinds of movement (a transfer between the family's accounts, a custody charge) and income in every currency: only dividends and coupons are income, and none of the ledger changes the return.")
def hidden_ledger(s):
    ledger = typed_ledger() + [
        {"date": "2026-07-01", "currency": "USD", "type": "transfer", "id": "internal", "amount": 50_000.0},
        {"date": "2026-08-03", "currency": "EUR", "type": "coupon", "id": "VHB003", "amount": 1_250.0},
        {"date": "2026-08-03", "currency": "GBP", "type": "custody", "id": "custodian", "amount": -600.0},
    ]
    got = run_performance(s, ledger=[dict(r) for r in ledger])
    want = ref_performance(typed_previous(), the_book(), ledger)
    expect.close(got["income"], want["income"], kind="money", what="the income from a mixed ledger")
    expect.close(got["return"], want["return"], kind="closed_form", what="the return with a mixed ledger")
