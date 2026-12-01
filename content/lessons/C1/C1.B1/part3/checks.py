import csv
import math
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


WEEK = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]


def the_book(holdings=None, private=None, base="GBP"):
    return reference(holdings or typed_holdings(), private or typed_private(), base=base)


def typed_quotes():
    return {r["id"]: (float(r["bid"]), float(r["ask"])) for r in table("quotes.csv")}


def typed_risk():
    return {r["ticker"]: float(r["daily_vol"]) for r in table("risk.csv")}


def typed_book():
    rows = table("cpit_book.csv")
    bids = sorted(((float(r["price"]), int(r["quantity"])) for r in rows if r["side"] == "BID"), key=lambda x: -x[0])
    asks = sorted(((float(r["price"]), int(r["quantity"])) for r in rows if r["side"] == "ASK"), key=lambda x: x[0])
    return bids, asks


def ref_walk(bids, quantity):
    """Fill level by level; returns (filled, money received)."""
    left, money = quantity, 0.0
    for price, size in bids:
        take = size if size < left else left
        money += take * price
        left -= take
        if left == 0:
            break
    return quantity - left, money


def adv(ticker, end=ON, days=20):
    vols = [int(r["volume"]) for r in table("prices.csv") if r["ticker"] == ticker and r["date"] <= end]
    return sum(vols[-days:]) / days


def ref_sale(holdings, book, quotes, risk, participation=0.2, coefficient=1.0, base="GBP", books=None):
    """Each line priced at mid from the book, then the cost and the unsold part taken off it."""
    rates = usd_rates(ON)
    close = {r["ticker"]: float(r["close"]) for r in table("prices.csv") if r["date"] == ON}
    structure = {r["fund_id"]: r["structure"] for r in table("funds.csv")}
    bonds = {r["bond_id"]: r for r in table("bonds.csv")}
    lines = []
    for h, line in zip(holdings, book["lines"]):
        k, i, q = h["kind"], h["id"], float(h["quantity"])
        fx = rates[h["currency"]] / rates[base]
        cost, unsold, settles = 0.0, 0.0, WEEK[1]
        if k == "cash":
            settles = WEEK[0]
        elif k == "share":
            v = adv(i)
            cap = int(participation * v)
            n = -(-q // cap)
            n_days = int(min(n, 4))
            sold = q if n <= 4 else 4 * cap
            cost = sold * close[i] * coefficient * risk[i] * ((sold / n_days) / v) ** 0.5
            unsold = (q - sold) * close[i]
            settles = WEEK[n_days]
        elif k == "bond":
            bid, ask = quotes[i]
            cost = (ask - bid) / 2 * q / 100
            lines.append({"id": i, "proceeds": q / 100 * (bid + accrued(bonds[i], ON)) * fx, "cost": cost * fx,
                          "unsold": 0.0, "settles": settles})
            continue
        elif k == "fund" and books and i in books:
            bids, asks = books[i]
            mid = (bids[0][0] + asks[0][0]) / 2
            filled, money = ref_walk(bids, q)
            lines.append({"id": i, "proceeds": money * fx, "cost": (filled * mid - money) * fx,
                          "unsold": (q - filled) * mid * fx, "settles": settles})
            continue
        elif k == "fund" and structure[i] != "open-ended fund":
            bid, ask = quotes[i]
            lines.append({"id": i, "proceeds": q * bid * fx, "cost": q * (ask - bid) / 2 * fx,
                          "unsold": 0.0, "settles": settles})
            continue
        elif k == "fund":
            settles = WEEK[3]
        else:
            unsold, settles = line["local"], None
        lines.append({"id": i, "proceeds": (line["local"] - cost - unsold) * fx, "cost": cost * fx,
                      "unsold": unsold * fx, "settles": settles})
    p, c, u = (sum(l[key] for l in lines) for key in ("proceeds", "cost", "unsold"))
    return {"lines": lines, "proceeds": p, "cost": c, "unsold": u, "cost_bps": c / (p + c) * 10_000}


def run_sale(s, **kwargs):
    holdings = typed_holdings()
    quotes = s.call("load_quotes", "quotes.csv")
    books = {"CPIT": s.call("load_book", "cpit_book.csv")}
    risk = s.call("load_risk", "risk.csv")
    return s.call("liquidation", [dict(h) for h in holdings], the_book(), quotes, books, risk, **kwargs)


def ref_default(**kwargs):
    return ref_sale(typed_holdings(), the_book(), typed_quotes(), typed_risk(), books={"CPIT": typed_book()}, **kwargs)


def same_line(got, want, ident):
    g = next((l for l in got["lines"] if l["id"] == ident), None)
    expect.true(g is not None, f"`liquidation(...)['lines']` has no line for {ident}.")
    w = next(l for l in want["lines"] if l["id"] == ident)
    for key in ("proceeds", "cost", "unsold"):
        expect.close(g[key], w[key], kind="money", what=f"{ident}'s {key}")
    expect.equal(g["settles"], w["settles"], what=f"{ident}'s settlement date")


@check("Liquid shares sell inside the participation limit", concept="fin.liquidity",
       feedback="The daily limit is 20% of the 20-day average volume, in whole shares. A holding below it sells in one day, with one slice costing coefficient x daily vol x sqrt(slice / ADV) of its value, and settles the next business day.")
def liquid_shares(s):
    got = run_sale(s)
    want = ref_default()
    for ident in ("AMM", "BWS", "ALD"):
        same_line(got, want, ident)


@check("Calder cannot all be sold in the week", concept="fin.trading_costs",
       feedback="Calder's limit is about 11,900 shares a day. Four days of selling settle by Friday; the rest is unsold, at its 30 October value. Each of the four slices pays the square-root cost on its own size.")
def thin_share(s):
    got = run_sale(s)
    want = ref_default()
    same_line(got, want, "CSM")


@check("Bonds and exchange-traded funds at the bid, settling Tuesday", concept="fin.bid_ask_spread",
       feedback="Selling at the bid gives up half the spread against the mid on every unit (every 100 of face for a bond). The buyer still pays the bond's accrued interest.")
def at_the_bid(s):
    got = run_sale(s)
    want = ref_default()
    for ident in ("VHB019", "VHB051", "VHB045", "MWEI"):
        same_line(got, want, ident)


@check("The Corran trust walks its order book", concept="fin.trading_costs",
       feedback="The book arrives in feed order: sort the bids from the highest price down (and the asks from the lowest up) before walking. Then take all of each bid level until the order is done or the book runs out. The cost is what the fill gave up against the mid; what the book cannot take is unsold for the week, at the mid.")
def cpit_walk(s):
    bids, asks = s.call("load_book", "cpit_book.csv")
    expect.equal(list(bids), typed_book()[0], what="the bids from load_book('cpit_book.csv'), best first")
    expect.equal(list(asks), typed_book()[1], what="the asks from load_book('cpit_book.csv'), best first")
    got = run_sale(s)
    want = ref_default()
    same_line(got, want, "CPIT")


@check("The open-ended fund at NAV on T+3, cash at once, the private stake unsold", concept="fin.participants",
       feedback="HAEF redeems at NAV with no spread, settling three business days after Monday. Cash is there on Monday. The private stake cannot be sold in a week: all of it is unsold and nothing settles (None).")
def the_rest(s):
    got = run_sale(s)
    want = ref_default()
    for ident in ("HAEF", "CASH-GBP", "CASH-ZAR", "FYNBOS2"):
        same_line(got, want, ident)


@check("Totals add back to the book, and the cost in basis points", concept="fin.trading_costs",
       feedback="Every pound of the book is either sold, spent on selling, or left unsold, so the three totals add back to the book's value. The basis points are the cost over the value sold before costs. If those hold and the totals still differ, look at the line rules.")
def totals(s):
    got = run_sale(s)
    want = ref_default()
    expect.close(got["proceeds"] + got["cost"] + got["unsold"], the_book()["total"], kind="money", what="proceeds + cost + unsold, against the book's total")
    for key in ("proceeds", "cost", "unsold"):
        mine = sum(line[key] for line in got["lines"])
        expect.close(got[key], mine, kind="money", what=f"liquidation(...)['{key}'] against your own lines")
    expect.close(got["cost_bps"], got["cost"] / (got["proceeds"] + got["cost"]) * 10_000, kind="closed_form", what="liquidation(...)['cost_bps'] from your own totals")
    for key in ("proceeds", "cost", "unsold"):
        expect.close(got[key], want[key], kind="money", what=f"liquidation(...)['{key}']")


@check("Participation and the impact coefficient are parameters", category="edge", concept="fin.liquidity")
def parameters(s):
    got = run_sale(s, participation=0.05, coefficient=1.5)
    want = ref_default(participation=0.05, coefficient=1.5)
    for ident in ("AMM", "CSM"):
        same_line(got, want, ident)


BOOK_LINES = [
    "The Rademeyer family: briefing for the first meeting, 2026-10-30",
    "Value: GBP 7,915,846 (shares 39.3%, bonds 21.2%, funds 22.3%, cash 7.5%, private 9.7%)",
    "By currency: GBP 29.0%, USD 32.5%, EUR 16.3%, ZAR 22.2%",
    "Return over 12 months: +2.1% in GBP (+0.4% at constant exchange rates, currency +1.6%); income received GBP 115,271",
    "Fees inside the holdings: GBP 31,755 a year (40 bps)",
    "Within a week: GBP 6,509,802 in settled cash by 2026-11-06, at a cost of GBP 28,294 (43 bps); GBP 1,377,750 cannot be sold in a week",
    "Private stake: valued at 2026-06-30; ZAR 6,000,000 still to be called (GBP 278,126)",
]


def the_text(s):
    book = the_book()
    private = typed_private()
    result = ref_performance(typed_previous(), book, typed_ledger())
    fees = ref_fees(book, private)
    sale = ref_sale(typed_holdings(), book, typed_quotes(), typed_risk(), books={"CPIT": typed_book()})
    text = s.call("briefing_book", "Rademeyer", book, result, fees, sale, private)
    expect.true(isinstance(text, str), f"`briefing_book(...)` should return text; it returned {type(text).__name__}.")
    lines = text.split("\n")
    expect.equal(len(lines), 7, what="the number of lines in the book")
    return lines


@check("The book's seven lines", category="quality", concept="py.fstrings",
       feedback="Kinds in the order shares, bonds, funds, cash, private and currencies GBP, USD, EUR, ZAR, each as a share of the total with one decimal place; returns with a sign; money in whole units with separators; basis points with no decimals; the still-to-be-called amount is the latest statement's commitment less its calls.")
def book_text(s):
    lines = the_text(s)
    for k in range(7):
        expect.equal(lines[k], BOOK_LINES[k], what=f"line {k + 1} of the book")


SMALL = [
    {"id": "TRS", "kind": "share", "currency": "GBP", "quantity": 100_000.0},
    {"id": "CASH-USD", "kind": "cash", "currency": "USD", "quantity": 25_000.0},
    {"id": "SGBE", "kind": "fund", "currency": "USD", "quantity": 900.0},
    {"id": "MWEF", "kind": "fund", "currency": "USD", "quantity": 5_000.0},
    {"id": "VHB034", "kind": "bond", "currency": "USD", "quantity": 300_000.0},
]
SMALL_QUOTES = {"SGBE": (119.35, 119.47), "VHB034": (97.20, 97.69)}
SMALL_RISK = {"TRS": 0.0232}


@check("Hidden check", hidden=True, concept="fin.liquidity",
       feedback="Another family, in dollars, with a share that needs more than one but fewer than four days of selling: it sells it all, in equal slices over just the days it needs, and settles the day after the last.")
def hidden_family(s):
    book = the_book(SMALL, [], base="USD")
    got = s.call("liquidation", [dict(h) for h in SMALL], book, dict(SMALL_QUOTES), {}, dict(SMALL_RISK), base="USD")
    want = ref_sale(SMALL, book, SMALL_QUOTES, SMALL_RISK, base="USD")
    for ident in ("TRS", "SGBE", "MWEF", "VHB034"):
        same_line(got, want, ident)
    expect.close(got["cost_bps"], want["cost_bps"], kind="closed_form", what="the hidden family's cost in bps")


def ref_text(family, book, result, fees, sale, private, base):
    """The book's format, written out independently."""
    total = book["total"]
    names = [("share", "shares"), ("bond", "bonds"), ("fund", "funds"), ("cash", "cash"), ("private", "private")]
    kinds = ", ".join("%s %.1f%%" % (n, 100 * book["by_kind"][k] / total) for k, n in names if k in book["by_kind"])
    ccys = ", ".join("%s %.1f%%" % (c, 100 * book["by_currency"][c] / total) for c in ("GBP", "USD", "EUR", "ZAR") if c in book["by_currency"])
    st = max((r for r in private if r["date"] <= ON), key=lambda r: r["date"])
    ccy = next(l["currency"] for l in book["lines"] if l["kind"] == "private")
    rates = usd_rates(ON)
    owed = st["commitment"] - st["called"]
    return [
        f"The {family} family: briefing for the first meeting, {ON}",
        f"Value: {base} {round(total):,} ({kinds})",
        f"By currency: {ccys}",
        "Return over 12 months: %+.1f%% in %s (%+.1f%% at constant exchange rates, currency %+.1f%%); income received %s %s"
        % (100 * result["return"], base, 100 * result["constant_currency"], 100 * result["currency_effect"], base, f"{round(result['income']):,}"),
        f"Fees inside the holdings: {base} {round(fees['total']):,} a year ({round(fees['bps'])} bps)",
        f"Within a week: {base} {round(sale['proceeds']):,} in settled cash by {WEEK[-1]}, at a cost of {base} {round(sale['cost']):,} "
        f"({round(sale['cost_bps'])} bps); {base} {round(sale['unsold']):,} cannot be sold in a week",
        f"Private stake: valued at {st['date']}; {ccy} {round(owed):,} still to be called ({base} {round(owed * rates[ccy] / rates[base]):,})",
    ]


@check("Hidden check", hidden=True, category="edge", concept="py.fstrings",
       feedback="The same family's book written in dollars: every money figure and the base's name must follow the base you are given, including the private stake's amount still to be called.")
def hidden_text(s):
    private = typed_private()
    book = the_book(base="USD")
    result = ref_performance(typed_previous(), book, typed_ledger(), base="USD")
    fees = ref_fees(book, private, base="USD")
    sale = ref_sale(typed_holdings(), book, typed_quotes(), typed_risk(), base="USD", books={"CPIT": typed_book()})
    text = s.call("briefing_book", "Rademeyer", book, result, fees, sale, private, base="USD")
    expect.true(isinstance(text, str), "`briefing_book(...)` should return text.")
    want = ref_text("Rademeyer", book, result, fees, sale, private, "USD")
    got = text.split("\n")
    expect.equal(len(got), 7, what="the number of lines in the dollar book")
    for k in (1, 3, 5, 6):
        expect.equal(got[k], want[k], what=f"line {k + 1} of the dollar book")
