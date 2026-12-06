def prompt_cache_cost(requests, prefix_tokens, uncached_rate, cached_rate):
    if not isinstance(requests,int) or isinstance(requests,bool) or requests<=0 or not isinstance(prefix_tokens,int) or isinstance(prefix_tokens,bool) or prefix_tokens<0:
        raise ValueError("positive requests and non-negative tokens required")
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or x<0 for x in (uncached_rate,cached_rate)):
        raise ValueError("non-negative USD per million rates required")
    uncached= requests*prefix_tokens*uncached_rate/1_000_000
    cached= prefix_tokens*(uncached_rate+(requests-1)*cached_rate)/1_000_000
    return {"uncached_usd":uncached,"cached_usd":cached,"savings_usd":uncached-cached,
            "misses_assumed":1,"currency":"USD"}

def response_cache_key(model_version, prompt_version, source_version, entitlement, ttl_minutes):
    values=(model_version,prompt_version,source_version,entitlement)
    if any(not isinstance(v,str) or not v for v in values): raise ValueError("all key dimensions required")
    if not isinstance(ttl_minutes,int) or isinstance(ttl_minutes,bool) or ttl_minutes<=0: raise ValueError("positive TTL required")
    return {"key":[*values],"ttl_minutes":ttl_minutes,"scope_safe":True,"response_cache_eligible":entitlement!="personal_advice"}

def cache_release_plan(requests, prefix_tokens, model_key, entitlement, ttl_minutes):
    if not isinstance(model_key,dict) or not all(k in model_key for k in ("model","prompt","source")):
        raise ValueError("complete model key required")
    bill=prompt_cache_cost(requests,prefix_tokens,2.0,0.4)
    key=response_cache_key(model_key["model"],model_key["prompt"],model_key["source"],entitlement,ttl_minutes)
    return {**bill,**key,"release":key["response_cache_eligible"],
            "limitations":"cache savings do not include changing input, output tokens, misses or stale invalidation risk"}
