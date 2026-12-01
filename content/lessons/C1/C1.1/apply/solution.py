import csv


def load_closes(path):
    """Dict from ISO date to close (GBP, as printed)."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["close"]) for row in csv.DictReader(handle)}


def load_actions(path):
    """List of dicts with keys ex_date, action and value (a float), in file order."""
    with open(path, newline="", encoding="utf-8") as handle:
        return [
            {"ex_date": row["ex_date"], "action": row["action"], "value": float(row["value"])}
            for row in csv.DictReader(handle)
        ]


def split_adjusted(closes, ex_date, ratio):
    """Closes before ex_date divided by ratio, in a new dict."""
    return {day: (close / ratio if day < ex_date else close) for day, close in closes.items()}


def total_return(closes, dividends, start, end):
    """Total return with dividends reinvested on their ex-dates."""
    days = [day for day in sorted(closes) if start <= day <= end]
    growth = 1.0
    for yesterday, today in zip(days, days[1:]):
        growth *= (closes[today] + dividends.get(today, 0.0)) / closes[yesterday]
    return growth - 1


def holding_report(closes, actions, shares, start, end):
    """A dict: shares_end, value_start, value_end, dividend_cash, price_return, total_return and line."""
    in_window = sorted(
        (a for a in actions if start < a["ex_date"] <= end), key=lambda a: a["ex_date"]
    )
    adjusted = dict(closes)
    dividends = {a["ex_date"]: a["value"] for a in in_window if a["action"] == "dividend"}
    held = shares
    cash = 0.0
    for action in in_window:
        if action["action"] == "split":
            ratio = action["value"]
            adjusted = split_adjusted(adjusted, action["ex_date"], ratio)
            dividends = {day: (d / ratio if day < action["ex_date"] else d) for day, d in dividends.items()}
            held *= ratio
        else:
            cash += action["value"] * held
    price = adjusted[end] / adjusted[start] - 1
    total = total_return(adjusted, dividends, start, end)
    value_end = held * closes[end]
    line = (
        f"Pellow Instruments: price return {price:+.1%}, total return {total:+.1%}, "
        f"{held:,.0f} shares worth GBP {value_end:,.2f}"
    )
    return {
        "shares_end": held,
        "value_start": shares * closes[start],
        "value_end": value_end,
        "dividend_cash": cash,
        "price_return": price,
        "total_return": total,
        "line": line,
    }


closes = load_closes("pellow_prices.csv")
actions = load_actions("pellow_actions.csv")
report = holding_report(closes, actions, 4_000, "2025-10-30", "2026-10-30")
print(report)
