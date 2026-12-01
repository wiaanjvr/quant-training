import tracemalloc
from array import array
from dataclasses import dataclass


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


@dataclass(slots=True)
class Bar:
    """One one-minute bar: ticker, minute (ISO text), closing price and volume traded."""

    ticker: str
    minute: str
    close: float
    volume: int


def read_bars(lines):
    """Yield one Bar per non-blank line, reading no further ahead than has been asked for."""
    for line in lines:
        text = line.strip()
        if not text:
            continue
        ticker, minute, close, volume = text.split(",")
        yield Bar(ticker, minute, float(close), int(volume))


def close_column(bars):
    """The closing prices of an iterable of bars, in order, as an array of doubles."""
    return array("d", (bar.close for bar in bars))


def average_close(lines):
    """Mean closing price of a stream of lines (None if it holds no bars), one bar in memory at a time."""
    total = 0.0
    count = 0
    for bar in read_bars(lines):
        total += bar.close
        count += 1
    if count == 0:
        return None
    return total / count


def peak_bytes(build):
    """Peak bytes Python allocated while build() ran, measured with tracemalloc."""
    tracemalloc.start()
    try:
        build()
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak


# Scratch area: five thousand lines shaped like the real file.
sample_lines = [
    f"HLX,2026-01-05T{9 + number // 60 % 7:02d}:{number % 60:02d},{100 + number % 250 / 100:.2f},{1000 + number % 900}"
    for number in range(5_000)
]
count = len(sample_lines)
print("bytes per bar, held as")
print("  dicts:        ", round(peak_bytes(lambda: load_as_dicts(sample_lines)) / count))
print("  Bar objects:  ", round(peak_bytes(lambda: list(read_bars(sample_lines))) / count))
print("  closes only:  ", round(peak_bytes(lambda: close_column(read_bars(sample_lines))) / count))
print("whole stream averaged in", peak_bytes(lambda: average_close(sample_lines)), "bytes")
