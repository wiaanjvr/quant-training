def panel_rank_split(dates, actual, minimum_train_dates=2):
    """Panel rank split with explicit validation."""
    if not dates or len(dates)!=len(actual): raise ValueError("dates and actual must be non-empty and equal")
    order=sorted(set(dates)); cut=max(1,min(int(minimum_train_dates),len(order)-1))
    train_dates=set(order[:cut]); train=[float(v) for d,v in zip(dates,actual) if d in train_dates]; test=[float(v) for d,v in zip(dates,actual) if d not in train_dates]
    if not test: raise ValueError("test period is empty")
    return {"train_dates":order[:cut],"test_dates":order[cut:],"train_rows":len(train),"test_rows":len(test),"train_mean":sum(train)/len(train),"leakage":any(d in train_dates for d in order[cut:])}

example_args = (['2025-01', '2025-01', '2025-02', '2025-03'], [0.1, 0.2, 0.3, 0.4], 2)

print("Demo loaded. The function runs, but no experiment variables have been created.")
