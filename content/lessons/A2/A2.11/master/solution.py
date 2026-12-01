import multiprocessing
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from researchlib import value_range


def refresh(tickers, download, allowance, connections=4, workers=4):
    """Refresh the watchlist: download fundamentals, then value each company.

    Returns {"valuations": {ticker: Valuation}, "failed": {ticker: reason}}, both in watchlist order.
    A reason is "no allowance" or the text of the vendor's ConnectionError.
    """
    tickers = list(tickers)

    # The allowance is settled here, by the one thread that touches the sheet, before any download
    # starts. Nothing is shared with the worker threads, so there is nothing to lock.
    remaining = allowance.read()
    funded = tickers[:remaining]
    allowance.write(remaining - len(funded))
    failed = {ticker: "no allowance" for ticker in tickers[len(funded):]}

    # Waiting on the vendor: threads, at most `connections` in flight.
    records = []
    if funded:
        with ThreadPoolExecutor(max_workers=connections) as pool:
            futures = [pool.submit(download, ticker) for ticker in funded]
            for ticker, future in zip(funded, futures):
                try:
                    records.append(future.result())
                except ConnectionError as error:
                    failed[ticker] = str(error)

    # Computing: processes, started only once the threads have finished and only if there is work to share.
    if len(records) < 2 or workers < 2:
        valued = [value_range(record) for record in records]
    else:
        fork = multiprocessing.get_context("fork")
        with ProcessPoolExecutor(max_workers=min(workers, len(records)), mp_context=fork) as pool:
            valued = list(pool.map(value_range, records))

    return {
        "valuations": {valuation.ticker: valuation for valuation in valued},
        "failed": {ticker: failed[ticker] for ticker in tickers if ticker in failed},
    }
