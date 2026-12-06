def review_net_spread(signals, returns, transaction_cost):
    """Concept recall: ml.prediction_to_portfolio."""
    if not signals or len(signals)!=len(returns) or transaction_cost<0: raise ValueError("signal inputs are invalid")
    ranks=sorted(range(len(signals)),key=lambda i:signals[i]); h=max(1,len(ranks)//2); gross=sum(returns[i] for i in ranks[-h:])/h-sum(returns[i] for i in ranks[:h])/h
    return {"gross":gross,"net":gross-2*float(transaction_cost)*len(signals),"turnover":float(len(signals))}
