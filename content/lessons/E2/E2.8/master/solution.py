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

def route_task(task, models):
    if task not in {"language_check","complex_extraction"}: raise ValueError("unknown task")
    requirements={"language_check":(.8,.01,.8),"complex_extraction":(.93,.05,2.5)}[task]
    selection=select_model(models,*requirements)
    return {**selection,"task":task,"authority":"draft_only"}

def route_with_fallback(task, models, confidence, required_schema_valid):
    if not isinstance(confidence,(int,float)) or isinstance(confidence,bool) or not 0<=confidence<=1 or not isinstance(required_schema_valid,bool):
        raise ValueError("confidence and schema state required")
    route=route_task(task,models)
    escalate=confidence<0.7 or not required_schema_valid
    fallback=sorted(models,key=lambda name:(-models[name]["quality"],models[name]["cost_usd"]))[0] if escalate else None
    return {**route,"confidence":confidence,"schema_valid":required_schema_valid,"fallback":fallback,
            "limitations":"a route chooses among measured candidates and does not create investment authority"}
