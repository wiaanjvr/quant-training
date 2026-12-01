"""Corporate actions behind one interface: each action knows how to apply itself."""


class CashDividend:
    """A cash dividend of `per_share`, in the account's currency, on every share held."""

    def __init__(self, per_share: float) -> None:
        if per_share < 0:
            raise ValueError(f"a dividend cannot be negative, got {per_share}")
        self.per_share = per_share

    def apply(self, shares: float, cash: float) -> tuple[float, float]:
        """Return (shares, cash) after the dividend is paid. The shares are unchanged."""
        return shares, cash + shares * self.per_share


class StockSplit:
    """A split or consolidation: every share held becomes `ratio` shares."""

    def __init__(self, ratio: float) -> None:
        if ratio <= 0:
            raise ValueError(f"a split ratio must be positive, got {ratio}")
        self.ratio = ratio

    def apply(self, shares: float, cash: float) -> tuple[float, float]:
        """Return (shares, cash) after the split. The cash is unchanged."""
        return shares * self.ratio, cash


def apply_actions(actions: list, shares: float, cash: float) -> tuple[float, float]:
    """Apply each action in order and return the final (shares, cash).

    Any object with an `apply(shares, cash)` method is an action: this function never asks which kind.
    """
    for action in actions:
        shares, cash = action.apply(shares, cash)
    return shares, cash


week = [CashDividend(per_share=1.25), StockSplit(ratio=2.0)]
print(apply_actions(week, 4_000, 10_000.00))
