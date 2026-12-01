class RiskProfile:
    """One of the firm's four client risk profiles, ordered from least risk to most."""

    SCALE = ("Cautious", "Balanced", "Growth", "Adventurous")   # least risk first

    def __init__(self, name):
        if name not in self.SCALE:
            raise ValueError(f"unknown risk profile {name!r}: expected one of {', '.join(self.SCALE)}")
        self.name = name

    def __eq__(self, other):
        if not isinstance(other, RiskProfile):
            return NotImplemented
        return self.name == other.name

    def __lt__(self, other):
        if not isinstance(other, RiskProfile):
            return NotImplemented
        return self.SCALE.index(self.name) < self.SCALE.index(other.name)

    def __repr__(self):
        return f"RiskProfile({self.name!r})"
