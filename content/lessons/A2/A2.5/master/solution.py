def _test_for(test, limit):
    """Return a function of one value: True when the value is known and meets the limit."""
    if test == "at_least":
        return lambda value: value is not None and value >= limit
    if test == "at_most":
        return lambda value: value is not None and value <= limit
    raise ValueError(f"unknown test {test!r}: use 'at_least' or 'at_most'")


def build_screen(criteria):
    """Return a screen: a function of one company giving the fields it fails on, in table order.

    The table is read once, here. An unknown test raises ValueError now, and later edits to the
    table do not reach the screen. A missing or None value fails its criterion.
    """
    tests = [(row["field"], _test_for(row["test"], row["limit"])) for row in criteria]

    def screen(company):
        return [field for field, passes in tests if not passes(company.get(field))]

    return screen


def with_tally(screen):
    """Return (counting_screen, tally): the same screen, and a function reporting what it has seen.

    tally() gives {"seen": companies screened, "passed": how many passed, "failed_on": field -> count}.
    """
    seen = 0
    passed = 0
    failed_on = {}

    def counting_screen(company):
        nonlocal seen, passed
        failures = screen(company)
        seen += 1
        if not failures:
            passed += 1
        for field in failures:
            failed_on[field] = failed_on.get(field, 0) + 1
        return failures

    def tally():
        return {"seen": seen, "passed": passed, "failed_on": dict(failed_on)}

    return counting_screen, tally


def shortlist(companies, screen, rank_by, top=None):
    """Return the tickers of the companies that pass `screen`, highest rank_by(company) first."""
    passing = [company for company in companies if not screen(company)]
    ranked = sorted(passing, key=rank_by, reverse=True)
    return [company["ticker"] for company in ranked[:top]]
