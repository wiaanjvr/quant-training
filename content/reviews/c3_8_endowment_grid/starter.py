import numpy as np


def funding_grid(grant, returns, growths):
    """Amount needed today for a perpetual grant: rows are returns, columns growth rates."""
    ...


print(funding_grid(250_000, [0.05, 0.06], [0.02, 0.03, 0.04]))
