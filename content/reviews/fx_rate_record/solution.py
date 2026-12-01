from dataclasses import dataclass


@dataclass(frozen=True)
class FxRate:
    """An exchange rate: one unit of `base` buys `rate` units of `quote`."""

    base: str
    quote: str
    rate: float

    def __post_init__(self) -> None:
        if self.rate <= 0:
            raise ValueError(f"rate must be above zero, got {self.rate}")


def invert(fx: FxRate) -> FxRate:
    """The same rate quoted the other way round, as a new FxRate."""
    return FxRate(fx.quote, fx.base, 1 / fx.rate)
