from abc import ABC, abstractmethod


class FeeSchedule(ABC):
    """How a client is charged. Subclasses say how the annual fee is worked out."""

    @abstractmethod
    def annual_fee(self, value):
        """Return the year's fee, in currency units, for a portfolio worth `value`."""

    def quarterly_fee(self, value):
        """Return one quarter's fee, in currency units: a quarter of the annual fee."""
        return self.annual_fee(value) / 4


class FlatFee(FeeSchedule):
    """One rate on the whole portfolio."""

    def __init__(self, rate):
        self.rate = rate

    def annual_fee(self, value):
        """Return value times the rate, in currency units."""
        return value * self.rate


class TieredFee(FeeSchedule):
    """One rate on the value up to a threshold, another on everything above it."""

    def __init__(self, threshold, first_rate, excess_rate):
        self.threshold = threshold
        self.first_rate = first_rate
        self.excess_rate = excess_rate

    def annual_fee(self, value):
        """Return the fee on the first slice plus the fee on the excess, in currency units."""
        first_slice = min(value, self.threshold)
        excess = max(value - self.threshold, 0)
        return first_slice * self.first_rate + excess * self.excess_rate
