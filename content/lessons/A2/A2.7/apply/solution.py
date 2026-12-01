from itertools import chain, groupby, pairwise

from vh.ticks import only_ticker, read_ticks


def all_ticks(paths):
    """Return one lazy stream of the ticks in several files, in the order of `paths`."""
    return chain.from_iterable(read_ticks(path) for path in paths)


def trade_date(tick):
    """Return the date part of a tick's timestamp, such as "2015-10-01"."""
    return tick["timestamp"][:10]


def daily_bars(ticks):
    """Yield one bar per day from the time-ordered ticks of one company.

    A bar is a dict: date as text, open, high, low and close in price units, volume in shares.
    """
    for date, day in groupby(ticks, key=trade_date):
        prices = []
        volume = 0
        for tick in day:
            prices.append(tick["price"])
            volume += tick["size"]
        yield {
            "date": date,
            "open": prices[0],
            "high": max(prices),
            "low": min(prices),
            "close": prices[-1],
            "volume": volume,
        }


def daily_returns(bars):
    """Yield (date, simple return as a decimal) for each bar after the first: close on the previous close."""
    for previous, current in pairwise(bars):
        yield current["date"], current["close"] / previous["close"] - 1


# Scratch area: Tobias's two questions. The ticks are streamed; the 64 returns are small enough to keep.
paths = ["ticks_2015_10.csv", "ticks_2015_11.csv", "ticks_2015_12.csv"]
hlx_ticks = only_ticker(all_ticks(paths), "HLX")
returns = list(daily_returns(daily_bars(hlx_ticks)))
print("daily bars:", len(returns) + 1)
print("largest one-day fall:", min(returns, key=lambda pair: pair[1]))
