import csv


def load_curves(path):
    """date -> {expiry: price}."""
    curves = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            curves.setdefault(row["date"], {})[row["expiry"]] = float(row["price_usd"])
    return curves


def load_spot(path, commodity):
    """date -> price for one commodity."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["price_usd"]) for row in csv.DictReader(handle) if row["commodity"] == commodity}


def next_expiry(curve):
    """The contract after the one expiring: YYYY-MM sorts in time order."""
    return sorted(curve)[1]


def roll_fund(curves, nav_start):
    """[(date, nav)] on every roll date, holding the next expiry after each roll."""
    dates = sorted(curves)
    nav = nav_start
    navs = [(dates[0], nav)]
    for start, end in zip(dates, dates[1:]):
        held = next_expiry(curves[start])
        nav = nav * curves[end][held] / curves[start][held]
        navs.append((end, nav))
    return navs


def oil_report(curves, spot, nav_start=25.0):
    """Spot and fund returns, the contango at each roll, the roll cost and the letter's line."""
    dates = sorted(curves)
    navs = roll_fund(curves, nav_start)
    spot_return = spot[dates[-1]] / spot[dates[0]] - 1
    fund_return = navs[-1][1] / navs[0][1] - 1
    contango = [curves[d][next_expiry(curves[d])] / curves[d][min(curves[d])] - 1 for d in dates[:-1]]
    roll_cost = (1 + fund_return) / (1 + spot_return) - 1
    line = f"Brent {spot_return:+.1%}, fund {fund_return:+.1%}: rolling cost {roll_cost:+.1%}"
    return {"spot_return": spot_return, "fund_return": fund_return, "contango": contango,
            "roll_cost": roll_cost, "line": line}


curves = load_curves("brent_futures.csv")
spot = load_spot("commodities.csv", "brent")
report = oil_report(curves, spot)
print(report["line"])
