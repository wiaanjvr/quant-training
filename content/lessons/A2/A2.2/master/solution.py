class MissingRate(ValueError):
    """An amount is in a currency the rate table cannot convert."""


class FxRates:
    """Exchange rates into one base currency: units of the base that one unit of each other currency buys."""

    def __init__(self, base, rates):
        self._base = base
        self._rates = dict(rates)  # a copy, so the caller's dict can change without changing this table

    @property
    def base(self):
        """The currency every amount is converted into."""
        return self._base

    def convert(self, amount, currency):
        """Return `amount` of `currency` expressed in the base currency."""
        if currency == self._base:
            return amount
        if currency not in self._rates:
            raise MissingRate(f"no rate from {currency} to {self._base}")
        return amount * self._rates[currency]


class Portfolio:
    """One client's holdings, valued in the base currency of its rate table."""

    def __init__(self, client, fx):
        self.client = client
        self._fx = fx  # a portfolio HAS a rate table
        self._holdings = []  # and HAS holdings; neither is exposed for callers to change

    @property
    def currency(self):
        """The currency the portfolio is valued in: the base currency of its rate table."""
        return self._fx.base

    @property
    def holdings(self):
        """The holdings, in the order they were added, as a tuple."""
        return tuple(self._holdings)

    def add(self, holding):
        """Add anything that has a `currency` and a `market_value()` and can be converted."""
        if not hasattr(holding, "currency") or not hasattr(holding, "market_value"):
            raise TypeError("a holding needs a currency and a market_value() method")
        self._fx.convert(holding.market_value(), holding.currency)  # raises MissingRate if it cannot be valued
        self._holdings.append(holding)

    def market_value(self):
        """Return the total value of the holdings, in the portfolio's currency."""
        return sum(self._fx.convert(holding.market_value(), holding.currency) for holding in self._holdings)

    def weights_by_currency(self):
        """Return a dict of currency -> share of the portfolio's value, as decimals. Empty if it is worth nothing."""
        total = self.market_value()
        if total == 0:
            return {}
        weights = {}
        for holding in self._holdings:
            share = self._fx.convert(holding.market_value(), holding.currency) / total
            weights[holding.currency] = weights.get(holding.currency, 0.0) + share
        return weights

    def return_since(self, previous_value):
        """Return the simple return, as a decimal, of today's value over `previous_value` (portfolio currency)."""
        if previous_value <= 0:
            raise ValueError(f"the previous value must be above zero: {previous_value}")
        return (self.market_value() - previous_value) / previous_value
