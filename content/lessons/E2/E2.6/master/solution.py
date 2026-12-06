def estimate_token_cost(requests, input_tokens, output_tokens, input_rate, output_rate):
    values=(requests,input_tokens,output_tokens)
    if any(not isinstance(x,int) or isinstance(x,bool) or x<0 for x in values) or requests==0:
        raise ValueError("non-negative counts and positive requests required")
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or x<0 for x in (input_rate,output_rate)):
        raise ValueError("non-negative USD per million rates required")
    per=(input_tokens*input_rate+output_tokens*output_rate)/1_000_000
    return {"cost_usd":per*requests,"cost_per_request_usd":per,"currency":"USD","input_output_units":"tokens"}

def capacity_plan(requests, input_tokens, output_tokens, rates, seconds_per_request, deadline_minutes, concurrency):
    if not isinstance(rates,dict) or not all(k in rates for k in ("input","output")):
        raise ValueError("input and output rates required")
    if seconds_per_request<=0 or deadline_minutes<=0 or not isinstance(concurrency,int) or isinstance(concurrency,bool) or concurrency<=0:
        raise ValueError("positive timing and concurrency required")
    cost=estimate_token_cost(requests,input_tokens,output_tokens,rates["input"],rates["output"])
    minutes=requests*seconds_per_request/(60*concurrency)
    return {**cost,"elapsed_minutes":minutes,"deadline_minutes":deadline_minutes,"meets_deadline":minutes<=deadline_minutes,"concurrency":concurrency}

def approve_batch_budget(plan, maximum_usd, maximum_p95_seconds):
    if not isinstance(plan,dict) or not isinstance(maximum_usd,(int,float)) or not isinstance(maximum_p95_seconds,(int,float)) or maximum_usd<0 or maximum_p95_seconds<0:
        raise ValueError("plan and non-negative budgets required")
    approved=plan.get("cost_usd",float("inf"))<=maximum_usd and plan.get("meets_deadline") is True and plan.get("seconds_per_request",0)<=maximum_p95_seconds
    return {**plan,"maximum_usd":maximum_usd,"maximum_p95_seconds":maximum_p95_seconds,"approved":approved,
            "limitations":"quoted rates and timing are measured for this workload, provider and date"}
