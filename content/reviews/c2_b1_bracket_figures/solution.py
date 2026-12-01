def to_millions(cells):
    """Filing-style figures in thousands, as strings, converted to floats in millions; NaN where unreadable."""
    values = []
    for cell in cells:
        text = cell.strip()
        if text == "-":
            values.append(0.0)
            continue
        negative = text.startswith("(") and text.endswith(")")
        try:
            number = float(text.strip("()").replace(",", ""))
        except ValueError:
            values.append(float("nan"))
            continue
        values.append((-number if negative else number) / 1000)
    return values


print(to_millions(["12,500", "(1,340)", "-", " 7,005 ", "n/a"]))
