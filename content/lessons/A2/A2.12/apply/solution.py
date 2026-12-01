import asyncio


async def fetch_watchlist(tickers, fetch, limit=5, timeout=1.0):
    """Fetch fundamentals for every ticker, at most `limit` requests in flight.

    Returns (data, problems): ticker -> fundamentals for the requests that answered, and
    ticker -> the exception that stopped the others (a TimeoutError for a request abandoned
    `timeout` seconds after it was sent). Both dicts are in watchlist order.
    """
    tickers = list(tickers)                 # one pass: the watchlist may be a generator
    slots = asyncio.Semaphore(limit)

    async def request(ticker):
        async with slots:                   # queue here, before the clock starts
            return await asyncio.wait_for(fetch(ticker), timeout)

    results = await asyncio.gather(*(request(ticker) for ticker in tickers), return_exceptions=True)

    data = {}
    problems = {}
    for ticker, result in zip(tickers, results):
        if isinstance(result, Exception):
            problems[ticker] = result
        else:
            data[ticker] = result
    return data, problems
