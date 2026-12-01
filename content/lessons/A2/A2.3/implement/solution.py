from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    """One rebalancing target: bring `ticker` to `weight` of the portfolio (a decimal: 0.05 means 5%)."""

    ticker: str
    weight: float
    note: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.weight, (int, float)):
            raise TypeError(f"weight must be a number, got {self.weight!r}")
        if not 0 <= self.weight <= 1:
            raise ValueError(f"weight must be a decimal between 0 and 1, got {self.weight}")


def target_value(portfolio_value: float, target: Target) -> float:
    """Value the holding should have, in the portfolio's currency."""
    return portfolio_value * target.weight


def target_values(portfolio_value: float, targets: list[Target]) -> dict[str, float]:
    """Dict of ticker -> target value, in the portfolio's currency."""
    return {target.ticker: target_value(portfolio_value, target) for target in targets}
