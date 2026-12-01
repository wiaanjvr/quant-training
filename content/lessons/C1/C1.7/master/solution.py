import csv


def load_prices(path):
    """fund_id -> {date: (nav, market_price or None)}."""
    prices = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            price = float(row["market_price"]) if row["market_price"] else None
            prices.setdefault(row["fund_id"], {})[row["date"]] = (float(row["nav"]), price)
    return prices


def load_index(path):
    """date -> index level."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["level"]) for row in csv.DictReader(handle)}


def realised_drag(navs, index, start, end):
    """1 - (growth of the fund relative to the index), annualised with 252 business days."""
    days = [day for day in sorted(navs) if start <= day <= end]
    fund_growth = navs[days[-1]][0] / navs[days[0]][0]
    index_growth = index[days[-1]] / index[days[0]]
    return 1 - (fund_growth / index_growth) ** (252 / (len(days) - 1))


def dealing_costs(nav, quote):
    """(entry, exit): the ask over NAV, and half the spread over the mid. Zero when dealing at NAV."""
    if quote is None:
        return 0.0, 0.0
    bid, ask = quote
    return ask / nav - 1, (ask - bid) / (ask + bid)


def memo(amount, gross, fund_ids, prices, index, quotes, start, end, years=30):
    """Per fund: drag, entry, exit, final and cost; and the funds ranked by final value."""
    free = amount * (1 + gross) ** years
    report = {}
    for fund_id in fund_ids:
        drag = realised_drag(prices[fund_id], index, start, end)
        entry, exit_cost = dealing_costs(prices[fund_id][end][0], quotes.get(fund_id))
        final = amount / (1 + entry) * ((1 + gross) * (1 - drag)) ** years * (1 - exit_cost)
        report[fund_id] = {"drag": drag, "entry": entry, "exit": exit_cost, "final": final, "cost": free - final}
    report["ranking"] = sorted(fund_ids, key=lambda fund_id: report[fund_id]["final"], reverse=True)
    return report


# Bid and ask on the exchange, 30 October 2026, USD. MWEF and HAEF deal at NAV.
quotes = {"MWEI": (59.3520, 59.3758)}

prices = load_prices("fund_prices.csv")
index = load_index("index.csv")
result = memo(1_000_000, 0.06, ["MWEI", "MWEF", "HAEF"], prices, index, quotes, "2023-11-01", "2026-10-30")
for fund_id in result["ranking"]:
    entry = result[fund_id]
    print(f"{fund_id}: drag {entry['drag']:.3%} a year, final USD {entry['final']:,.0f}, cost USD {entry['cost']:,.0f}")
