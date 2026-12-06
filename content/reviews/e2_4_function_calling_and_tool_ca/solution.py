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
