"""vendors: simulated price sources for your scratch area.

Provided for you: import it, do not edit it. The sandbox has no network, so latency is simulated.

    from vendors import HOLDINGS, tidewater, terminal
"""

import asyncio
import time

HOLDINGS = ["HLX", "ORB", "VHG", "KDR", "TMS", "PYR", "SLT", "ALD"]

_PRICES = {"HLX": 101.5, "ORB": 55.2, "VHG": 23.75, "KDR": 80.0, "TMS": 12.4, "PYR": 5.85, "ALD": 147.3}
_attempts = {}


async def tidewater(ticker):
    """Tidewater's price service: an async function. An answer takes about a tenth of a second.

    Some tickers misbehave on purpose:
      ORB  the line drops (ConnectionError) on the first attempt and works after that
      KDR  not covered: LookupError, however often you ask
      SLT  not covered either
      PYR  never answers: the request hangs for thirty seconds
    """
    _attempts[ticker] = _attempts.get(ticker, 0) + 1
    if ticker == "PYR":
        await asyncio.sleep(30)
    await asyncio.sleep(0.1)
    if ticker == "ORB" and _attempts[ticker] == 1:
        raise ConnectionError("Tidewater dropped the line for ORB")
    if ticker in ("KDR", "SLT"):
        raise LookupError(f"Tidewater does not cover {ticker}")
    return _PRICES[ticker]


def terminal(ticker):
    """The old dealing terminal: an ordinary blocking function, about a tenth of a second a call.

    It has a price for everything in HOLDINGS except SLT, for which it raises LookupError. Its prices
    are the previous close, so they can differ a little from Tidewater's.
    """
    time.sleep(0.1)
    if ticker not in _PRICES:
        raise LookupError(f"the terminal has no price for {ticker}")
    return round(_PRICES[ticker] * 0.995, 2)
