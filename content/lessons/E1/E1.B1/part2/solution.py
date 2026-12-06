def e1_boss_inference(logits, temperature, source_ids):
    from math import exp,isfinite
    if not isinstance(logits,list) or not logits or not isinstance(source_ids,list) or len(source_ids)!=len(logits):
        raise ValueError("one source ID per logit required")
    if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) for x in logits) or not isinstance(temperature,(int,float)) or isinstance(temperature,bool) or temperature<=0:
        raise ValueError("finite logits and positive temperature required")
    shifted=[float(x)/temperature for x in logits]; peak=max(shifted); exps=[exp(x-peak) for x in shifted]
    probs=[x/sum(exps) for x in exps]; chosen=max(range(len(probs)),key=probs.__getitem__)
    return {"choice":source_ids[chosen],"probabilities":probs,"verified":bool(source_ids[chosen]),
            "hallucination_control":"a source ID is provenance, not a guarantee; check the claim"}
