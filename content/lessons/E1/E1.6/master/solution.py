def next_token_distribution(logits, temperature, top_p):
    from math import exp,isfinite
    if not isinstance(logits,list) or not logits or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) for x in logits):
        raise ValueError("finite logits required")
    if not isinstance(temperature,(int,float)) or isinstance(temperature,bool) or temperature<=0 or not 0 < float(top_p) <= 1:
        raise ValueError("temperature must be positive and top_p in (0, 1]")
    scaled=[float(x)/float(temperature) for x in logits]; peak=max(scaled)
    exps=[exp(x-peak) for x in scaled]; total=sum(exps); probs=[x/total for x in exps]
    ordered=sorted(range(len(probs)),key=lambda i:(-probs[i],i))
    kept=[]; cumulative=0.0
    for index in ordered:
        kept.append(index); cumulative+=probs[index]
        if cumulative>=float(top_p): break
    return {"probabilities":probs,"allowed_token_ids":kept,"greedy_token_id":ordered[0],
            "factual_verification":"not established by sampling"}

def sample_control_card(logits, runs, temperature, top_p):
    if not isinstance(runs,int) or isinstance(runs,bool) or runs<=0:
        raise ValueError("runs must be a positive integer")
    rows=[next_token_distribution(logits,temperature,top_p) for _ in range(runs)]
    return {"runs":rows,"run_count":runs,"requires":"source verification and deterministic tools for material claims"}

def audit_inference_plan(logits, temperature, top_p, seed, has_source):
    if not isinstance(seed,int) or isinstance(seed,bool) or seed<0 or not isinstance(has_source,bool):
        raise ValueError("seed and source flag required")
    distribution=next_token_distribution(logits,temperature,top_p)
    return {**distribution,"seed":seed,"verified":has_source,
            "release":has_source and len(distribution["allowed_token_ids"])>0,
            "limitations":"low temperature and a seed improve reproducibility, not factuality"}
