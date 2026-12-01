from dataclasses import dataclass


class Target:
    """One rebalancing target: bring `ticker` to `weight` of the portfolio (a decimal: 0.05 means 5%)."""

    ...


def target_value(portfolio_value, target):
    """Value the holding should have, in the portfolio's currency."""
    ...


def target_values(portfolio_value, targets):
    """Dict of ticker -> target value, in the portfolio's currency."""
    ...


# Scratch area. Run executes this file; Submit assesses Target and the two functions.
