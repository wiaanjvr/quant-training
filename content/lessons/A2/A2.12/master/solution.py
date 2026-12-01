import asyncio


def backoff(base, cap=1.0):
    """Yield pauses in seconds for ever: base, then double each time, never more than cap."""
    pause = base
    while True:
        yield min(pause, cap)
        pause *= 2


async def morning_prices(tickers, primary, terminal, limit=4, timeout=0.5, attempts=3, base_delay=0.05):
    """Price every ticker, from the primary service if possible and from the terminal if not.

    Returns ticker -> (price, "primary"), (price, "terminal") or None, in the order of `tickers`.
    """
    tickers = list(tickers)
    places = asyncio.Semaphore(limit)

    async def from_primary(ticker):
        """The primary's price, or None once it is clear that the primary will not supply one."""
        pauses = backoff(base_delay)
        for attempt in range(attempts):
            try:
                async with places:                          # a place is held for one attempt only
                    return await asyncio.wait_for(primary(ticker), timeout)
            except LookupError:
                return None                                 # not covered: another attempt cannot help
            except (ConnectionError, TimeoutError):
                if attempt < attempts - 1:
                    await asyncio.sleep(next(pauses))       # pausing, with the place already given back
        return None

    async def quote(ticker):
        price = await from_primary(ticker)
        if price is not None:
            return (price, "primary")
        try:
            # The terminal blocks, so it runs on a thread and the event loop stays free.
            return (await asyncio.to_thread(terminal, ticker), "terminal")
        except LookupError:
            return None

    quotes = await asyncio.gather(*(quote(ticker) for ticker in tickers))
    return dict(zip(tickers, quotes))
