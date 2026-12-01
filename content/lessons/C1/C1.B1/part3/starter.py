import csv
import math

from vh import market
from vh.bonds import accrued_interest

ON = "2026-10-30"
START = "2025-10-30"
INCOME = ("dividend", "coupon")
WEEK = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"]


def load_holdings(path):
    """The custodian's holdings: id, kind, currency and quantity (a float), in file order."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [
            {"id": row["id"], "kind": row["kind"], "currency": row["currency"], "quantity": float(row["quantity"])}
            for row in csv.DictReader(handle)
        ]


def load_private(path):
    """The private fund's statements in date order, every figure but the date as a float."""
    with open(path, newline="", encoding="utf-8") as handle:
        rows = [{key: (value if key == "date" else float(value)) for key, value in row.items()} for row in csv.DictReader(handle)]
    return sorted(rows, key=lambda row: row["date"])


def latest_statement(private, on):
    """The private fund's latest statement dated on or before `on`, whatever order the statements are in."""
    known = [row for row in private if row["date"] <= on]
    if not known:
        raise ValueError(f"no private fund statement on or before {on}")
    return max(known, key=lambda row: row["date"])


def local_value(holding, closes, bonds, funds, private, on):
    """(value in the holding's currency, the date of the price used)."""
    kind, ident, quantity = holding["kind"], holding["id"], holding["quantity"]
    if kind == "share":
        if ident not in closes:
            raise ValueError(f"no closing price for share {ident} on {on}")
        return quantity * closes[ident], on
    if kind == "bond":
        if ident not in bonds:
            raise ValueError(f"no price for bond {ident}")
        bond = bonds[ident]
        return quantity / 100 * (bond["clean_price"] + accrued_interest(bond, on)), on
    if kind == "fund":
        fund = funds.get(ident)
        if fund is None or fund["nav"] is None:
            raise ValueError(f"no price for fund {ident} on {on}")
        price = fund["market_price"] if fund["market_price"] is not None else fund["nav"]
        return quantity * price, on
    if kind == "cash":
        return quantity, on
    if kind == "private":
        latest = latest_statement(private, on)
        return latest["nav"] * quantity, latest["date"]
    raise ValueError(f"unknown kind {kind!r} for {ident}")


def value_book(holdings, private, on=ON, base="GBP"):
    """Every holding valued in its own currency and in base, with totals by kind and currency."""
    closes = market.closes("prices.csv", on)
    rates = market.fx("fx_rates.csv", on)
    funds = market.funds("funds.csv", "fund_prices.csv", on)
    bonds = market.bonds("bonds.csv")
    lines, stale = [], []
    by_kind, by_currency = {}, {}
    for holding in holdings:
        if holding["currency"] not in rates:
            raise ValueError(f"no exchange rate for {holding['currency']} ({holding['id']})")
        local, priced_on = local_value(holding, closes, bonds, funds, private, on)
        in_base = local * rates[holding["currency"]] / rates[base]
        lines.append({"id": holding["id"], "kind": holding["kind"], "currency": holding["currency"],
                      "local": local, "base": in_base})
        if priced_on < on:
            stale.append(holding["id"])
        by_kind[holding["kind"]] = by_kind.get(holding["kind"], 0.0) + in_base
        by_currency[holding["currency"]] = by_currency.get(holding["currency"], 0.0) + in_base
    return {"lines": lines, "by_kind": by_kind, "by_currency": by_currency,
            "total": sum(line["base"] for line in lines), "stale": stale}



def load_statement(path):
    """The previous manager's statement: id, kind, currency, and quantity and value as floats."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [
            {"id": row["id"], "kind": row["kind"], "currency": row["currency"],
             "quantity": float(row["quantity"]), "value": float(row["value"])}
            for row in csv.DictReader(handle)
        ]


def load_ledger(path):
    """The cash ledger: date, currency, type, id and amount (a float), in file order."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [dict(row, amount=float(row["amount"])) for row in csv.DictReader(handle)]


def performance(previous, book, ledger, start=START, end=ON, base="GBP"):
    """The year's return in base, by currency and in total, split into constant-currency and currency effects."""
    rates_start = market.fx("fx_rates.csv", start)
    rates_end = market.fx("fx_rates.csv", end)
    price = lambda rates, currency: rates[currency] / rates[base]
    currencies = sorted({row["currency"] for row in previous} | {line["currency"] for line in book["lines"]})
    by_currency = {}
    start_total = end_total = constant_total = 0.0
    for currency in currencies:
        local_start = sum(row["value"] for row in previous if row["currency"] == currency)
        local_end = sum(line["local"] for line in book["lines"] if line["currency"] == currency)
        local = local_end / local_start - 1
        fx_return = price(rates_end, currency) / price(rates_start, currency) - 1
        by_currency[currency] = {
            "start": local_start * price(rates_start, currency),
            "end": local_end * price(rates_end, currency),
            "local": local,
            "currency": fx_return,
            "base": (1 + local) * (1 + fx_return) - 1,
        }
        start_total += local_start * price(rates_start, currency)
        end_total += local_end * price(rates_end, currency)
        constant_total += local_end * price(rates_start, currency)
    total = end_total / start_total - 1
    constant = constant_total / start_total - 1
    income = sum(
        row["amount"] * price(market.fx("fx_rates.csv", row["date"]), row["currency"])
        for row in ledger if row["type"] in INCOME
    )
    return {"by_currency": by_currency, "start": start_total, "end": end_total, "return": total,
            "constant_currency": constant, "currency_effect": (1 + total) / (1 + constant) - 1, "income": income}


def fee_drag(book, private, on=ON, base="GBP"):
    """Charges inside the holdings for a year, in base: fund ongoing charges and the private fund's fee."""
    funds = market.funds("funds.csv", "fund_prices.csv", on)
    rates = market.fx("fx_rates.csv", on)
    items = {}
    for line in book["lines"]:
        if line["kind"] == "fund":
            items[line["id"]] = funds[line["id"]]["ongoing_charge"] * line["base"]
        elif line["kind"] == "private":
            latest = latest_statement(private, on)
            fee_local = latest["management_fee"] * latest["commitment"]
            items[line["id"]] = fee_local * rates[line["currency"]] / rates[base]
    total = sum(items.values())
    return {"items": items, "total": total, "bps": total / book["total"] * 10_000}



def load_quotes(path):
    """{id: (bid, ask)} for the exchange-traded funds and bonds (bonds quoted clean, per 100)."""
    pass


def load_book(path):
    """(bids, asks): lists of (price, quantity) tuples, best level first (C1.3)."""
    pass


def load_risk(path):
    """{ticker: daily volatility} from Ingrid's risk system."""
    pass


def liquidation(holdings, book, quotes, books, risk, participation=0.2, coefficient=1.0, on=ON, base="GBP"):
    """What a sale starting on Monday 2 November turns into settled cash by Friday 6 November, and at what cost."""
    pass


def briefing_book(family, book, result, fees, sale, private, on=ON, base="GBP"):
    """The text of the briefing book, one line per finding."""
    pass


holdings = load_holdings("rademeyer_holdings.csv")
private = load_private("fynbos_statement.csv")
book = value_book(holdings, private)
result = performance(load_statement("previous_statement.csv"), book, load_ledger("cash_ledger.csv"))
fees = fee_drag(book, private)
sale = liquidation(holdings, book, load_quotes("quotes.csv"), {"CPIT": load_book("cpit_book.csv")}, load_risk("risk.csv"))
print(briefing_book("Rademeyer", book, result, fees, sale, private))
