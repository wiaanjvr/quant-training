import csv
import math
import statistics


def load_funds(path):
    """fund_id -> the row as a dict, ongoing_charge as a float, in file order."""
    funds = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            row["ongoing_charge"] = float(row["ongoing_charge"])
            funds[row["fund_id"]] = row
    return funds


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


def tracking(fund, index):
    """(difference, error): tracking difference and annualised tracking error."""
    difference = (fund[-1] / fund[0] - 1) - (index[-1] / index[0] - 1)
    daily = [(fund[t] / fund[t - 1] - 1) - (index[t] / index[t - 1] - 1) for t in range(1, len(fund))]
    return difference, statistics.stdev(daily) * math.sqrt(252)


def review(funds, prices, index, start, end):
    """One dict per fund: returns, premiums and, for index trackers, tracking figures."""
    sheet = []
    for fund_id, row in funds.items():
        days = [day for day in sorted(prices[fund_id]) if start <= day <= end]
        navs = [prices[fund_id][day][0] for day in days]
        market = [prices[fund_id][day][1] for day in days]
        entry = {
            "fund_id": fund_id,
            "charge": row["ongoing_charge"],
            "nav_return": navs[-1] / navs[0] - 1,
            "price_return": None,
            "premium": None,
            "premium_low": None,
            "premium_high": None,
            "tracking_difference": None,
            "tracking_error": None,
        }
        if market[0] is not None:
            premiums = [price / nav - 1 for price, nav in zip(market, navs)]
            entry["price_return"] = market[-1] / market[0] - 1
            entry["premium"] = premiums[-1]
            entry["premium_low"] = min(premiums)
            entry["premium_high"] = max(premiums)
        if "index.csv" in row["benchmark"]:
            levels = [index[day] for day in days]
            entry["tracking_difference"], entry["tracking_error"] = tracking(navs, levels)
        sheet.append(entry)
    return sheet


funds = load_funds("funds.csv")
prices = load_prices("fund_prices.csv")
index = load_index("index.csv")
for row in review(funds, prices, index, "2025-10-30", "2026-10-30"):
    td = row["tracking_difference"]
    print(row["fund_id"], f"NAV {row['nav_return']:+.2%}", "TD", "n/a" if td is None else f"{td:+.2%}")
