from dataclasses import dataclass


class FxRate:
    """An exchange rate: one unit of `base` buys `rate` units of `quote`."""

    ...


def invert(fx):
    """The same rate quoted the other way round, as a new FxRate."""
    ...
