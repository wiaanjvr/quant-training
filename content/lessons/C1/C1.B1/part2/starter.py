import csv

from vh import market
from vh.bonds import accrued_interest

ON = "2026-10-30"
START = "2025-10-30"
INCOME = ("dividend", "coupon")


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
    pass


def load_ledger(path):
    """The cash ledger: date, currency, type, id and amount (a float), in file order."""
    pass


def performance(previous, book, ledger, start=START, end=ON, base="GBP"):
    """The year's return in base, by currency and in total, split into constant-currency and currency effects."""
    pass


def fee_drag(book, private, on=ON, base="GBP"):
    """Charges inside the holdings for a year, in base: fund ongoing charges and the private fund's fee."""
    pass


holdings = load_holdings("rademeyer_holdings.csv")
private = load_private("fynbos_statement.csv")
book = value_book(holdings, private)
print(performance(load_statement("previous_statement.csv"), book, load_ledger("cash_ledger.csv")))
print(fee_drag(book, private))
