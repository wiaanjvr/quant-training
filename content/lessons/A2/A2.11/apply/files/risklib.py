"""risklib: the stress engine maintained by Ingrid Solberg's risk team.

Provided for you: import it, do not edit it. A copy sits in your workspace beside your code.

    from risklib import Portfolio, Scenario, simulate_tail, sample_book, shipments, reset_shipments
"""

import os
import random
from dataclasses import dataclass

_shipments = {}


@dataclass(frozen=True)
class Portfolio:
    """One client's portfolio. `weights` are decimals, one per holding, that sum to 1."""

    client_id: str
    weights: tuple

    def __reduce__(self):
        # Python calls this whenever a Portfolio is pickled, which is what sending one to another
        # process means. risklib keeps count, because serialisation is a cost nobody sees.
        _shipments[self.client_id] = _shipments.get(self.client_id, 0) + 1
        return (Portfolio, (self.client_id, self.weights))

    def __deepcopy__(self, memo):
        return self  # frozen, and built from immutable parts: a copy would be the same portfolio


@dataclass(frozen=True)
class Scenario:
    """A stress scenario. `shock` and `vol` are decimals: a shock of -0.20 is a 20% market fall."""

    name: str
    shock: float  # the market's average move in this scenario
    vol: float  # how widely the simulated outcomes scatter around that average
    paths: int = 4_000  # simulated outcomes per portfolio


@dataclass(frozen=True)
class TailResult:
    """One portfolio under one scenario."""

    client_id: str
    scenario: str
    tail_return: float  # a decimal return: -0.23 means the portfolio loses 23%
    pid: int  # the process that computed it, kept for the audit trail


def simulate_tail(portfolio, scenario):
    """The 1-in-20 bad outcome for one portfolio under one scenario, as a TailResult.

    Simulates `scenario.paths` outcomes. In each, the whole market moves by a random amount centred on
    `scenario.shock`, and every holding adds a random move of its own. `tail_return` is the 5th
    percentile of the simulated portfolio returns: in 1 simulated outcome in 20 the portfolio did that
    badly or worse. The draws are normal, which real markets are not, so read the figure as a yardstick
    for comparing portfolios under one set of assumptions, not as a forecast.

    Pure Python and CPU-bound. The same portfolio and scenario always give the same answer.
    Raises ValueError if the weights do not sum to 1.
    """
    total_weight = sum(portfolio.weights)
    if abs(total_weight - 1.0) > 1e-6:
        raise ValueError(f"{portfolio.client_id}: weights sum to {total_weight:.4f}, not 1")
    rng = random.Random(f"{portfolio.client_id}|{scenario.name}")
    outcomes = []
    for _ in range(scenario.paths):
        market = rng.gauss(scenario.shock, scenario.vol)
        outcome = 0.0
        for weight in portfolio.weights:
            outcome += weight * (market + rng.gauss(0.0, scenario.vol))
        outcomes.append(outcome)
    outcomes.sort()
    return TailResult(portfolio.client_id, scenario.name, outcomes[scenario.paths // 20], os.getpid())


def shipments():
    """How many times each portfolio has been pickled by this process: client id -> count."""
    return dict(_shipments)


def reset_shipments():
    """Start the pickle count again from zero."""
    _shipments.clear()


def sample_book():
    """Eight portfolios and four scenarios to experiment with: returns (portfolios, scenarios)."""
    portfolios = [
        Portfolio("OKA", (0.30, 0.25, 0.20, 0.15, 0.10)),
        Portfolio("MAR", (0.22, 0.19, 0.17, 0.14, 0.11, 0.09, 0.08)),
        Portfolio("VAL", (0.50, 0.30, 0.20)),
        Portfolio("HAR", (0.125,) * 8),
        Portfolio("SOL", (0.40, 0.35, 0.25)),
        Portfolio("DUB", (0.20,) * 5),
        Portfolio("LAU", (0.60, 0.40)),
        Portfolio("RAM", (0.10,) * 10),
    ]
    scenarios = [
        Scenario("equity crash", -0.25, 0.12, paths=12_000),
        Scenario("rate shock", -0.10, 0.08, paths=12_000),
        Scenario("currency slide", -0.06, 0.10, paths=12_000),
        Scenario("slow grind", -0.03, 0.05, paths=12_000),
    ]
    return portfolios, scenarios
