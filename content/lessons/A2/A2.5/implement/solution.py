def at_most(field, limit):
    """Build a rule: True when the company's value for `field` is known and at most `limit`."""

    def rule(company):
        value = company[field]
        return value is not None and value <= limit

    return rule


def at_least(field, limit):
    """Build a rule: True when the company's value for `field` is known and at least `limit`."""

    def rule(company):
        value = company[field]
        return value is not None and value >= limit

    return rule


def negate(rule):
    """Build a rule that is True exactly when `rule` is False."""

    def opposite(company):
        return not rule(company)

    return opposite


def all_of(rules):
    """Build one rule that is True when every rule in the list is True."""

    def combined(company):
        return all(rule(company) for rule in rules)

    return combined


def screen(companies, rule):
    """Return the tickers of the companies that pass `rule`, in the order given."""
    return [company["ticker"] for company in companies if rule(company)]


# Tobias's request, read the way he said it.
universe = [
    {"ticker": "FNM", "pe": 14.2, "roe": 0.1437, "debt_to_equity": 0.57},
    {"ticker": "GRB", "pe": 10.4, "roe": 0.0997, "debt_to_equity": 2.47},
    {"ticker": "HLD", "pe": None, "roe": -0.1735, "debt_to_equity": 0.46},
    {"ticker": "CPM", "pe": 12.3, "roe": 0.1280, "debt_to_equity": 1.02},
    {"ticker": "SLP", "pe": 13.3, "roe": 0.1479, "debt_to_equity": 0.31},
]
quality = at_least("roe", 0.12)
cheap = at_most("pe", 15)
indebted = at_least("debt_to_equity", 1.0)
print(screen(universe, all_of([quality, cheap, negate(indebted)])))
