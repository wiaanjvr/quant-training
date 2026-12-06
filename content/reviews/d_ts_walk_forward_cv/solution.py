def review_d_ts_walk_forward_cv(n, train, test):
 if train<2 or test<1 or n<train+test: raise ValueError("invalid split")
 return {"folds":[{"train":[0,s+train],"test":[s+train,s+train+test]} for s in range(0,n-train-test+1,test)]}
