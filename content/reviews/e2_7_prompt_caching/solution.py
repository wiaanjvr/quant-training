def prompt_cache_cost(requests, prefix_tokens, uncached_rate, cached_rate):
    if not isinstance(requests,int) or isinstance(requests,bool) or requests<=0 or not isinstance(prefix_tokens,int) or isinstance(prefix_tokens,bool) or prefix_tokens<0:
        raise ValueError("positive requests and non-negative tokens required")
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or x<0 for x in (uncached_rate,cached_rate)):
        raise ValueError("non-negative USD per million rates required")
    uncached= requests*prefix_tokens*uncached_rate/1_000_000
    cached= prefix_tokens*(uncached_rate+(requests-1)*cached_rate)/1_000_000
    return {"uncached_usd":uncached,"cached_usd":cached,"savings_usd":uncached-cached,
            "misses_assumed":1,"currency":"USD"}
