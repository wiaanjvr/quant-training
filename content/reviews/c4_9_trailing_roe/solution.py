QUARTER_BEFORE = {"03-31": ("12-31", -1), "06-30": ("03-31", 0), "09-30": ("06-30", 0), "12-31": ("09-30", 0)}


def previous_quarter(period_end):
    """The quarter end before an ISO quarter-end date."""
    month_day, shift = QUARTER_BEFORE[period_end[5:]]
    return f"{int(period_end[:4]) + shift}-{month_day}"


def trailing_roe(filings, date):
    """Trailing-twelve-month ROE as known on `date`, or None when four consecutive quarters are not known."""
    known = sorted((f for f in filings if f["published_on"] <= date), key=lambda f: f["published_on"])
    latest = {f["period_end"]: f for f in known}          # a later version of a quarter replaces an earlier one
    if not latest:
        return None
    quarters = [max(latest)]
    for _ in range(3):
        quarters.append(previous_quarter(quarters[-1]))
    if any(q not in latest for q in quarters):
        return None
    equity = latest[quarters[0]]["total_equity_m"]
    if equity <= 0:
        return None
    return sum(latest[q]["net_income_m"] for q in quarters) / equity
