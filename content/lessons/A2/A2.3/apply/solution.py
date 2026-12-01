from dataclasses import dataclass, field, replace


@dataclass(frozen=True, order=True)
class PriceObservation:
    """One closing price: a fact, never edited. `price` is per share, in `currency`."""

    obs_date: str
    ticker: str
    price: float
    currency: str = "USD"
    source: str = "vendor"

    def __post_init__(self) -> None:
        if self.price <= 0:
            raise ValueError(f"price must be above zero, got {self.price}")


def corrected(observation: PriceObservation, new_price: float) -> PriceObservation:
    """A new observation with the corrected price, marked as a correction. The original is untouched."""
    return replace(observation, price=new_price, source="correction")


@dataclass
class PriceHistory:
    """The closes recorded for one share, in the order they were added."""

    ticker: str
    observations: list[PriceObservation] = field(default_factory=list)

    def add(self, observation: PriceObservation) -> None:
        """Record an observation. Raises ValueError if it is for a different share."""
        if observation.ticker != self.ticker:
            raise ValueError(f"{observation.ticker} does not belong in the {self.ticker} history")
        self.observations.append(observation)

    def latest(self) -> PriceObservation | None:
        """The observation with the latest date (the most recently added on a tie), or None if empty."""
        newest = None
        for observation in self.observations:
            if newest is None or observation.obs_date >= newest.obs_date:
                newest = observation
        return newest
