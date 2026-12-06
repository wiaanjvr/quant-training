def dispatch_tool(name, arguments, allowed_names):
    if not isinstance(name,str) or not isinstance(arguments,dict) or not isinstance(allowed_names,list):
        raise ValueError("tool proposal required")
    if name not in allowed_names: return {"status":"denied","result":None,"reason":"tool_not_allowed"}
    if name!="return_on_equity": return {"status":"denied","result":None,"reason":"unknown_tool"}
    if set(arguments)!={"net_income","equity"}: return {"status":"denied","result":None,"reason":"invalid_arguments"}
    income=arguments["net_income"]; equity=arguments["equity"]
    if not isinstance(income,(int,float)) or isinstance(income,bool) or not isinstance(equity,(int,float)) or isinstance(equity,bool) or equity<=0:
        return {"status":"denied","result":None,"reason":"invalid_arguments"}
    return {"status":"ok","result":income/equity,"reason":None}

def run_tool_loop(proposals, allowed_names, max_calls):
    if not isinstance(proposals,list) or not proposals or not isinstance(max_calls,int) or isinstance(max_calls,bool) or max_calls<=0:
        raise ValueError("proposals and positive call cap required")
    events=[]
    for proposal in proposals[:max_calls]:
        if not isinstance(proposal,dict): raise ValueError("proposal must be an object")
        events.append(dispatch_tool(proposal.get("name"),proposal.get("arguments"),allowed_names))
    return {"events":events,"called":min(len(proposals),max_calls),"truncated":len(proposals)>max_calls,"state_changes":0}

def audit_tool_plan(proposals, max_calls):
    report=run_tool_loop(proposals,["return_on_equity"],max_calls)
    denied=sum(event["status"]=="denied" for event in report["events"])
    return {**report,"denied":denied,"permission_model":"read_only",
            "limitations":"tool success proves the arithmetic call, not the truth or use of the source values"}
