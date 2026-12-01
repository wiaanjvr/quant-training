"""researchlib: the valuation simulation used by Tobias Harrow's research desk.

Provided for you: import it, do not edit it. A copy sits in your workspace beside your code.

    from researchlib import Fundamentals, Valuation, value_range
"""

import os
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Fundamentals:
    """What the vendor sends for one company. Rates are decimals: 0.06 is 6% a year."""

    ticker: str
    eps: float  # last year's earnings per share, in the share's currency
    growth: float  # expected yearly growth in earnings
    growth_vol: float  # how uncertain each year's growth is
    discount_rate: float  # the yearly return an owner requires
    exit_pe: float  # price/earnings multiple assumed at the end of year five
    paths: int = 10_000  # simulated five-year paths


@dataclass(frozen=True)
class Valuation:
    """A range of simulated values per share, in the share's currency."""

    ticker: str
    low: float  # 10th percentile of the simulated values
    mid: float  # median
    high: float  # 90th percentile
    pid: int  # the process that computed it, kept for the audit trail


def value_range(fundamentals):
    """Simulate a company's value per share and return the range as a Valuation.

    Each path grows earnings for five years at a random yearly rate centred on `growth`, discounts each
    year's earnings at `discount_rate`, and adds the discounted value of selling at `exit_pe` times the
    fifth year's earnings. The model is deliberately simple. Its output shows how far the value moves
    when the growth assumption does. It is a range of what-ifs, not a price target.

    Pure Python and CPU-bound. The same fundamentals always give the same answer.
    """
    rng = random.Random(fundamentals.ticker)
    values = []
    for _ in range(fundamentals.paths):
        eps = fundamentals.eps
        discount = 1.0
        value = 0.0
        for _year in range(5):
            eps *= 1 + rng.gauss(fundamentals.growth, fundamentals.growth_vol)
            discount *= 1 + fundamentals.discount_rate
            value += eps / discount
        value += eps * fundamentals.exit_pe / discount
        values.append(value)
    values.sort()
    count = len(values)
    return Valuation(
        fundamentals.ticker, values[count // 10], values[count // 2], values[(9 * count) // 10], os.getpid()
    )
