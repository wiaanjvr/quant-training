def forecast_origins(n,train,test,purge):
 if not all(isinstance(v,int) for v in (n,train,test,purge)) or train<2 or test<1 or purge<0 or train+test+purge>n: raise ValueError("invalid origins")
 return [{"train":[0,start+train],"test":[start+train+purge,start+train+purge+test]} for start in range(0,n-train-test-purge+1,test)]
