"""Risk measures shared across Vale & Harrow. Every figure is a decimal: -0.25 is a fall of 25%."""

from vh.formatting import as_percent
from vh.returns import simple_return


def period_returns(prices):
    """Simple returns between consecutive prices, as decimals: one fewer item than `prices`."""
    return [simple_return(earlier, later) for earlier, later in zip(prices, prices[1:])]


def max_drawdown(prices):
    """Worst fall from a running peak, as a negative decimal; 0.0 if the price never fell."""
    if len(prices) < 2:
        return 0.0
    peak = prices[0]
    worst = 0.0
    for price in prices:
        if price > peak:
            peak = price
        drawdown = price / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


def risk_line(label, prices):
    """One line for a report: '<label>: max drawdown <percentage>'."""
    return f"{label}: max drawdown {as_percent(max_drawdown(prices))}"


if __name__ == "__main__":
    # Runs when this file is executed directly; skipped when it is imported as vh.risk.
    sample_prices = [100.0, 120.0, 90.0, 110.0, 80.0]
    print(period_returns(sample_prices))
    print(risk_line("Sample", sample_prices))
