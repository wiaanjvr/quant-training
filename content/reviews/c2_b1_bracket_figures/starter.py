def to_millions(cells):
    """Filing-style figures in thousands, as strings, converted to floats in millions; NaN where unreadable."""
    ...


print(to_millions(["12,500", "(1,340)", "-", " 7,005 ", "n/a"]))
