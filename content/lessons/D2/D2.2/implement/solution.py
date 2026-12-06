def build_regression_design_row(debt, sector, levels, interaction=False):
    """Build a sector design row."""
    if not isinstance(levels, list) or not levels or len(set(levels)) != len(levels) or sector not in levels:
        raise ValueError("levels must be unique and contain sector")
    if not isinstance(interaction, bool):
        raise ValueError("interaction must be boolean")
    value = float(debt)
    indicators = [1.0 if sector == level else 0.0 for level in levels[1:]]
    row = [1.0, value] + indicators
    if interaction:
        row += [value * indicator for indicator in indicators]
    return row
