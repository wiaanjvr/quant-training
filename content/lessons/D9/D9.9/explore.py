def risk_controlled_weights(expected_returns, variances, forecast_weight=0.5, risk_penalty=2.0):
    """Risk controlled weights with explicit validation."""
    n=len(expected_returns)
    if n!=2 or len(variances)!=2 or any(v<=0 for v in variances): raise ValueError("this allocation requires exactly two positive variances")
    q=float(forecast_weight)
    if not 0<=q<=1 or risk_penalty<=0: raise ValueError("forecast weight and risk penalty are invalid")
    mu=[q*float(x)+(1-q)*(sum(expected_returns)/n) for x in expected_returns]
    raw=(float(mu[0])-float(mu[1]))/float(risk_penalty)+float(variances[1])/(float(variances[0])+float(variances[1]))
    w=max(0.0,min(1.0,raw)); weights=[w,1-w]
    return {"weights":weights,"maximum_weight":max(weights),"forecast_weight":q,"neutral_weight":.5}

example_args = ([0.04, 0.02], [0.02, 0.01], 0.5, 2)

print("Demo loaded. The function runs, but no experiment variables have been created.")
