class RiskProfile:
    """One of the firm's four client risk profiles."""

    SCALE = ("Cautious", "Balanced", "Growth", "Adventurous")   # least risk first

    def __init__(self, name):
        ...

    def __eq__(self, other):
        ...

    def __lt__(self, other):
        ...

    def __repr__(self):
        ...
