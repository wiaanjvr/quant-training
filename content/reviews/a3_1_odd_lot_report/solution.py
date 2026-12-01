import numpy as np


def report_quantities(quantities, minimum):
    """A copy of quantities with every count below minimum set to 0; quantities itself is unchanged."""
    shown = quantities.copy()  # the book keeps its odd lots; only the report hides them
    shown[shown < minimum] = 0
    return shown
