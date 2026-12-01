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


def family():
    return table("rademeyer_holdings.csv"), table("fynbos_statement.csv")


def book(s, base="GBP"):
    holdings = s.call("load_holdings", "rademeyer_holdings.csv")
    private = s.call("load_private", "fynbos_statement.csv")
    if base == "GBP":
        return s.call("value_book", holdings, private)
    return s.call("value_book", holdings, private, base=base)


def line_for(result, ident):
    found = [line for line in result["lines"] if line["id"] == ident]
    expect.true(len(found) == 1, f"`value_book(...)['lines']` should have exactly one line for {ident}.")
    return found[0]


def compare_lines(got, want, ids, what="local"):
    for ident in ids:
        g = line_for(got, ident)
        w = next(line for line in want["lines"] if line["id"] == ident)
        expect.close(g[what], w[what], kind="money", what=f"the {what} value of {ident}")


@check("The files load in the stated shapes", concept="py.dicts",
       feedback="Holdings in file order with float quantities; the private statements sorted by date, every figure but the date a float.")
def loads(s):
    holdings = s.call("load_holdings", "rademeyer_holdings.csv")
    expect.equal([h["id"] for h in holdings], [r["id"] for r in table("rademeyer_holdings.csv")], what="the ids from load_holdings(...)")
    expect.is_type(holdings[0]["quantity"], float, what="load_holdings(...)[0]['quantity']")
    private = s.call("load_private", "fynbos_statement.csv")
    expect.equal([r["date"] for r in private], ["2025-06-30", "2026-06-30"], what="the dates from load_private(...)")
    expect.is_type(private[-1]["nav"], float, what="load_private(...)[-1]['nav']")


@check("Shares at the close, in their own currencies", concept="py.functions")
def shares(s):
    compare_lines(book(s), reference(*family()), ["AMM", "BWS", "ALD", "CSM"])


@check("Bonds at clean price plus accrued interest", concept="fin.price_yield",
       feedback="A bond's value is its face value / 100 x (clean price + accrued interest per 100). The clean price alone leaves out the interest the buyer would pay the seller.")
def bonds(s):
    compare_lines(book(s), reference(*family()), ["VHB019", "VHB051", "VHB045"])


@check("Exchange-traded funds at market price, open-ended funds at NAV", concept="fin.pooled_vehicles",
       feedback="MWEI and CPIT trade on an exchange: the family could get their market price, and CPIT's is well below its NAV. HAEF deals only at NAV.")
def funds(s):
    compare_lines(book(s), reference(*family()), ["MWEI", "HAEF", "CPIT"])


@check("Cash, and the private stake at its latest NAV, flagged stale", concept="fin.illiquidity",
       feedback="The private stake is worth the latest NAV dated on or before 30 October, and that NAV is from June: list its id in 'stale'.")
def cash_private(s):
    got, want = book(s), reference(*family())
    compare_lines(got, want, ["CASH-GBP", "CASH-ZAR", "FYNBOS2"])
    expect.equal(list(got["stale"]), ["FYNBOS2"], what="value_book(...)['stale']")


@check("Every line in pounds through the dollar rates", concept="fin.fx_return",
       feedback="The price of one unit of a currency in pounds is its USD rate over the pound's USD rate, both on 30 October. Multiply each line's own value by it.")
def in_pounds(s):
    got = book(s)
    usd = {r["currency"]: float(r["usd_per_unit"]) for r in table("fx_rates.csv") if r["date"] == ON}
    usd["USD"] = 1.0
    for line in got["lines"]:
        expect.close(line["base"], line["local"] * usd[line["currency"]] / usd["GBP"], kind="money",
                     what=f"{line['id']}'s value in pounds, from your own local value")


@check("Totals by kind, by currency and overall", concept="py.dicts",
       feedback="Each total adds the lines' values in pounds; 'by_kind' and 'by_currency' have one entry for each kind and currency present.")
def totals(s):
    got, want = book(s), reference(*family())
    expect.equal(sorted(got["by_kind"]), sorted(want["by_kind"]), what="the kinds in 'by_kind'")
    expect.equal(sorted(got["by_currency"]), sorted(want["by_currency"]), what="the currencies in 'by_currency'")
    for key in want["by_kind"]:
        mine = sum(line["base"] for line in got["lines"] if line["kind"] == key)
        expect.close(got["by_kind"][key], mine, kind="money", what=f"by_kind['{key}'] against your own lines")
    for key in want["by_currency"]:
        mine = sum(line["base"] for line in got["lines"] if line["currency"] == key)
        expect.close(got["by_currency"][key], mine, kind="money", what=f"by_currency['{key}'] against your own lines")
    expect.close(got["total"], sum(line["base"] for line in got["lines"]), kind="money", what="value_book(...)['total'] against your own lines")


@check("A holding with no price raises ValueError naming it", category="edge", concept="py.exceptions",
       feedback="A share the firm's data does not know must stop the book: raise ValueError with the holding's id in the message, rather than value it at zero.")
def unpriced(s):
    holdings = s.call("load_holdings", "rademeyer_holdings.csv")
    holdings = holdings + [{"id": "KOPJE", "kind": "share", "currency": "ZAR", "quantity": 1_000.0}]
    private = s.call("load_private", "fynbos_statement.csv")
    fn = s.fn("value_book")
    try:
        fn(holdings, private)
    except ValueError as exc:
        expect.true("KOPJE" in str(exc), f"The ValueError should name the holding; it says {str(exc)!r}.")
        return
    except Exception as exc:
        expect.true(False, f"`value_book` raised {type(exc).__name__} for an unpriced share, not ValueError.")
    expect.true(False, "`value_book` returned a book with an unpriced share in it; it should raise ValueError.")


OTHER = [
    {"id": "KGLD", "kind": "fund", "currency": "USD", "quantity": "2500"},
    {"id": "SGBE", "kind": "fund", "currency": "USD", "quantity": "1200"},
    {"id": "MWEF", "kind": "fund", "currency": "USD", "quantity": "10000"},
    {"id": "HXR", "kind": "share", "currency": "EUR", "quantity": "3000"},
    {"id": "VHB003", "kind": "bond", "currency": "EUR", "quantity": "250000"},
    {"id": "CASH-GBP", "kind": "cash", "currency": "GBP", "quantity": "80000"},
    {"id": "STAKE", "kind": "private", "currency": "EUR", "quantity": "1"},
]
OTHER_PRIVATE = [
    {"date": "2026-12-31", "nav": "905000", "commitment": "1000000", "called": "800000", "management_fee": "0.015"},
    {"date": "2026-09-30", "nav": "870000", "commitment": "1000000", "called": "750000", "management_fee": "0.015"},
    {"date": "2026-06-30", "nav": "845000", "commitment": "1000000", "called": "700000", "management_fee": "0.015"},
]


def other(s, base):
    holdings = [dict(h, quantity=float(h["quantity"])) for h in OTHER]
    private = [{k: (v if k == "date" else float(v)) for k, v in r.items()} for r in OTHER_PRIVATE]
    return s.call("value_book", holdings, private, base=base)


@check("Hidden check", hidden=True, concept="fin.pooled_vehicles",
       feedback="Another family, in euros: a gold ETC and a bond ETF valued at market price, an open-ended fund at NAV, an annual-coupon euro bond, and pounds converted into euros through the dollar.")
def hidden_euro_family(s):
    got = other(s, "EUR")
    want = reference(OTHER, OTHER_PRIVATE, base="EUR")
    for w in want["lines"]:
        g = line_for(got, w["id"])
        expect.close(g["base"], w["base"], kind="money", what=f"the hidden family's {w['id']} in euros")
    expect.close(got["total"], want["total"], kind="money", what="the hidden family's total")


@check("Hidden check", hidden=True, category="edge", concept="fin.private_market_returns",
       feedback="Private statements can arrive in any order and can include one dated after the valuation date. Use the latest NAV dated on or before it, and flag it stale if it is earlier.")
def hidden_private_dates(s):
    got = other(s, "USD")
    want = reference(OTHER, OTHER_PRIVATE, base="USD")
    expect.close(line_for(got, "STAKE")["local"], 870_000.0, kind="money", what="the hidden stake's value")
    expect.equal(list(got["stale"]), want["stale"], what="the hidden family's stale ids")
