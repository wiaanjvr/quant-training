# Explore: change the class, run, and look at the output and the Variables panel.
# Nothing here is graded.


class Position:
    """A holding of one security: its ticker, the units held and the price per unit."""

    notes = []      # assigned in the class body: look closely at who shares it

    def __init__(self, ticker, quantity, price):
        self.ticker = ticker
        self.quantity = quantity
        self.price = price

    def market_value(self):
        """Return quantity times price, in the security's currency."""
        return self.quantity * self.price

    def add_note(self, text):
        """Attach a note to this position."""
        self.notes.append(text)

    def __repr__(self):
        return f"Position({self.ticker!r}, {self.quantity!r}, {self.price!r})"


helix = Position("HLX", 1_500, 84.20)
orbis = Position("ORB", 4_000, 31.50)
custodian_helix = Position("HLX", 1_500, 84.20)     # the custodian's record of the same holding

print(helix, "is worth", helix.market_value())
print("Same as the custodian's record?", helix == custodian_helix)

helix.add_note("Trim before year end")
print("Notes on Orbis:", orbis.notes)

orbis.price = -31.50                                # Tuesday's correction file
print("Orbis is now worth", orbis.market_value())
