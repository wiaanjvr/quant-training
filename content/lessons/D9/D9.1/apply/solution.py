def signal_economics(signals, returns, transaction_cost=0.0):
    """Signal economics with explicit validation."""
    if len(signals)!=len(returns) or not signals: raise ValueError("signals and returns must be non-empty and equal length")
    ranks=sorted(range(len(signals)),key=lambda i:signals[i]); n=len(ranks); half=n//2
    long=sum(float(returns[i]) for i in ranks[n-half:])/(half or 1)
    short=sum(float(returns[i]) for i in ranks[:half])/(half or 1)
    gross=long-short; cost=2*float(transaction_cost)*n
    return {"long_return":long,"short_return":short,"gross_spread":gross,"net_spread":gross-cost,"effective_observations":n}
