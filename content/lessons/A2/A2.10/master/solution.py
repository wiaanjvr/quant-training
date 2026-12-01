# Assessment: the look-through report.
# The legacy report is kept as the reference; look_through, restricted_exposure and morning_report replace it.
import time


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


def fund_breakdown(funds):
    """A function giving, for any instrument, the shares behind one pound of it: {share: fraction}.

    Each fund is opened once and remembered. The memory belongs to this call of fund_breakdown, so it is
    built from the `funds` it was given and is discarded with the function that is returned.
    """
    opened = {}

    def breakdown(instrument):
        if instrument not in funds:
            return {instrument: 1.0}    # a share is entirely itself
        if instrument not in opened:
            shares = {}
            for constituent, weight in funds[instrument].items():
                for share, fraction in breakdown(constituent).items():
                    shares[share] = shares.get(share, 0.0) + weight * fraction
            opened[instrument] = shares
        return opened[instrument]

    return breakdown


def exposures_of(holdings, breakdown):
    """Share -> pounds, for one client's holdings, scaling each instrument's per-pound breakdown."""
    exposures = {}
    for instrument, amount in holdings.items():
        for share, fraction in breakdown(instrument).items():
            exposures[share] = exposures.get(share, 0.0) + amount * fraction
    return exposures


def look_through(holdings, funds):
    """Share -> pounds ultimately invested in it, for one client's holdings."""
    return exposures_of(holdings, fund_breakdown(funds))


def restricted_exposure(exposures, restricted):
    """Total of the exposures whose share is on the restricted list (any iterable of tickers)."""
    names = set(restricted)
    return sum(amount for ticker, amount in exposures.items() if ticker in names)


def morning_report(book, funds, restricted):
    """Client -> restricted exposure in pounds. Funds are opened, and the list is indexed, once per report."""
    breakdown = fund_breakdown(funds)
    names = set(restricted)
    report = {}
    for client, holdings in book.items():
        exposures = exposures_of(holdings, breakdown)
        report[client] = sum(amount for ticker, amount in exposures.items() if ticker in names)
    return report


def best_of(function, *args, repeat=3):
    """Shortest wall-clock time, in seconds, of `repeat` calls to function(*args)."""
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        function(*args)
        best = min(best, time.perf_counter() - start)
    return best


# Scratch area: the evidence. The same numbers first, then the timing.
morning = sample_morning()
old_report = morning_report_legacy(*morning)
new_report = morning_report(*morning)
largest_gap = max(abs(new_report[client] - old_report[client]) for client in old_report)
print(f"largest difference from the legacy report: {largest_gap:.2e} pounds")
before = best_of(morning_report_legacy, *morning, repeat=2)
after = best_of(morning_report, *morning)
print(f"{before * 1000:.0f} ms -> {after * 1000:.2f} ms: {before / after:.0f} times faster on 60 clients")
