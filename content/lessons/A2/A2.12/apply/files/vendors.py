"""vendors: a simulated Castlegate Data service for your scratch area.

Provided for you: import it, do not edit it. The sandbox has no network, so latency is asyncio.sleep.

    from vendors import WATCHLIST, castlegate, peak_in_flight
"""

import asyncio

WATCHLIST = ["HLX", "ORB", "VHG", "KDR", "TMS", "PYR", "SLT", "ALD", "HXR", "NGB", "KSC", "VRC"]

_state = {"in_flight": 0, "peak": 0}


async def castlegate(ticker):
    """Fundamentals for one company, as a dict. A request takes about a tenth of a second.

    Two tickers misbehave on purpose. KDR is not covered: the request raises LookupError.
    PYR never answers in any reasonable time: the request hangs for thirty seconds.
    """
    _state["in_flight"] += 1
    _state["peak"] = max(_state["peak"], _state["in_flight"])
    try:
        await asyncio.sleep(30 if ticker == "PYR" else 0.1)
        if ticker == "KDR":
            raise LookupError(f"Castlegate does not cover {ticker}")
        size = sum(ord(letter) for letter in ticker)
        return {"ticker": ticker, "eps": round(size / 60, 2), "revenue_m": float(size * 4)}
    finally:
        _state["in_flight"] -= 1


def peak_in_flight():
    """The largest number of requests that have been in flight at once since this module was imported."""
    return _state["peak"]
