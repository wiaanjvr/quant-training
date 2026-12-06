def paired_eval(candidate, baseline):
    if not isinstance(candidate,list) or not isinstance(baseline,list) or not candidate or len(candidate)!=len(baseline):
        raise ValueError("paired non-empty lists required")
    if any(not isinstance(x,int) or isinstance(x,bool) or x not in (0,1) for x in candidate+baseline):
        raise ValueError("scores must be 0 or 1")
    diff=[a-b for a,b in zip(candidate,baseline)]
    return {"candidate_rate":sum(candidate)/len(candidate),"baseline_rate":sum(baseline)/len(baseline),
            "difference":sum(diff)/len(diff),"sample_size":len(diff),"paired_regressions":[i for i,x in enumerate(diff) if x<0]}
