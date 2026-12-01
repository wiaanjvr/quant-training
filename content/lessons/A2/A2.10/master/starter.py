# Assessment: the look-through report.
# The report as Risk runs it today is below. Write look_through, restricted_exposure and morning_report to
# Ingrid's specification. Leave the legacy functions as they are: they are your reference and your baseline.


def expand(instrument, amount, funds, exposures):
    """Add `amount` of `instrument` to `exposures`, opening funds up until only shares are left."""
    if instrument in funds:
        for constituent, weight in funds[instrument].items():
            expand(constituent, amount * weight, funds, exposures)
    else:
        exposures[instrument] = exposures.get(instrument, 0.0) + amount


def look_through_legacy(holdings, funds):
    """Share -> pounds ultimately invested in it, for one client's holdings."""
    exposures = {}
    for instrument, amount in holdings.items():
        expand(instrument, amount, funds, exposures)
    return exposures


def restricted_exposure_legacy(exposures, restricted):
    """Total of the exposures whose share is on the restricted list."""
    total = 0.0
    for ticker, amount in exposures.items():
        if ticker in restricted:
            total += amount
    return total


def morning_report_legacy(book, funds, restricted):
    """Client -> restricted exposure in pounds, for every client in the book."""
    report = {}
    for client, holdings in book.items():
        exposures = look_through_legacy(holdings, funds)
        report[client] = restricted_exposure_legacy(exposures, restricted)
    return report


def sample_morning():
    """One morning's inputs in about the real shape: (book, funds, restricted)."""
    letters = "ABC"
    funds = {}
    for level in range(7):
        for place, letter in enumerate(letters):
            if level == 6:    # the bottom layer of funds holds shares only
                funds[f"FUND{level}{letter}"] = {f"{letter}{number:02d}": 0.125 for number in range(8)}
            else:             # every other layer holds the three funds of the layer below, and one share
                below = [f"FUND{level + 1}{letters[(place + step) % 3]}" for step in range(3)]
                funds[f"FUND{level}{letter}"] = {below[0]: 0.45, below[1]: 0.30, below[2]: 0.20, f"D{level}{letter}": 0.05}
    book = {
        f"Client {number:03d}": {
            f"FUND0{letters[number % 3]}": 400_000.0 + 1_000.0 * number,
            f"FUND0{letters[(number + 1) % 3]}": 250_000.0,
            f"X{number % 7:02d}": 50_000.0,
        }
        for number in range(60)
    }
    restricted = [f"R{number:04d}" for number in range(1_500)] + ["A03", "B07", "D2A", "X03", "A03"]
    return book, funds, restricted
