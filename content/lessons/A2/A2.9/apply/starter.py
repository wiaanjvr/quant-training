# Apply: what a year of bars costs.
# Dev's loader is below, for reference and for measuring against. Write Bar, read_bars, close_column,
# average_close and peak_bytes to the specification in the brief.


def load_as_dicts(lines):
    """Dev's loader: every bar becomes a dict, and every dict is kept."""
    bars = []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        ticker, minute, close, volume = text.split(",")
        bars.append({"ticker": ticker, "minute": minute, "close": float(close), "volume": int(volume)})
    return bars


# Scratch area: five thousand lines shaped like the real file.
sample_lines = [
    f"HLX,2026-01-05T{9 + number // 60 % 7:02d}:{number % 60:02d},{100 + number % 250 / 100:.2f},{1000 + number % 900}"
    for number in range(5_000)
]
