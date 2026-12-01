class FeeSchedule:
    """How a client is charged. Subclasses say how the annual fee is worked out."""

    def annual_fee(self, value):
        ...

    def quarterly_fee(self, value):
        ...


class FlatFee(FeeSchedule):
    def __init__(self, rate):
        ...

    def annual_fee(self, value):
        ...


class TieredFee(FeeSchedule):
    def __init__(self, threshold, first_rate, excess_rate):
        ...

    def annual_fee(self, value):
        ...
