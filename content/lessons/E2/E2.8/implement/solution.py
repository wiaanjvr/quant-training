def select_model(models, minimum_quality, maximum_usd, maximum_latency):
    if not isinstance(models,dict) or not models: raise ValueError("models mapping required")
    if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and x>=0 for x in (minimum_quality,maximum_usd,maximum_latency)):
        raise ValueError("non-negative constraints required")
    eligible=[]
    for name,row in models.items():
        if not isinstance(row,dict) or not all(k in row for k in ("quality","cost_usd","latency_s")): raise ValueError("model measurements incomplete")
        if row["quality"]>=minimum_quality and row["cost_usd"]<=maximum_usd and row["latency_s"]<=maximum_latency:
            eligible.append(name)
    if not eligible: return {"model":None,"reason":"no_eligible_model","eligible":[]}
    chosen=min(eligible,key=lambda name:(models[name]["cost_usd"],models[name]["latency_s"],name))
    return {"model":chosen,"reason":"cheapest eligible","eligible":sorted(eligible)}
