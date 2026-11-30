def top_movers(returns, count):
    """The `count` tickers with the largest absolute returns, biggest first, ties alphabetical."""
    ordered = sorted(returns, key=lambda ticker: (-abs(returns[ticker]), ticker))
    return ordered[:count]
