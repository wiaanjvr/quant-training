def assemble_context(candidates, token_budget, output_reserve):
    if not isinstance(candidates,list) or not candidates or not isinstance(token_budget,int) or isinstance(token_budget,bool) or not isinstance(output_reserve,int) or isinstance(output_reserve,bool) or token_budget<=0 or output_reserve<0 or output_reserve>=token_budget:
        raise ValueError("candidates and valid token budget required")
    selected=[]; seen=set(); used=0; capacity=token_budget-output_reserve
    for row in candidates:
        if not isinstance(row,dict) or not all(k in row for k in ("id","text","tokens")): raise ValueError("chunk fields incomplete")
        if row["tokens"]<=0 or not isinstance(row["tokens"],int): raise ValueError("positive integer token count required")
        key=row["text"];
        if key in seen or used+row["tokens"]>capacity: continue
        seen.add(key); selected.append(row.copy()); used+=row["tokens"]
    return {"chunks":selected,"used_tokens":used,"remaining":capacity-used,"output_reserve":output_reserve}

def validate_citations(answer, assembled):
    if not isinstance(answer,str) or not isinstance(assembled,list): raise ValueError("answer and assembled context required")
    import re
    cited=re.findall(r"\[([A-Za-z0-9_.:-]+)\]",answer); known={row.get("id") for row in assembled}
    invalid=[item for item in cited if item not in known]
    return {"cited_ids":cited,"invalid_ids":invalid,"valid":bool(cited) and not invalid}

def finalise_grounded_answer(answer, candidates, required_fact, budget, reserve):
    assembled=assemble_context(candidates,budget,reserve)
    if not isinstance(required_fact,str) or not required_fact: raise ValueError("required fact required")
    citations=validate_citations(answer,assembled["chunks"])
    support=any(required_fact.lower() in row["text"].lower() for row in assembled["chunks"])
    state="answer" if citations["valid"] and support else "abstain"
    return {**assembled,**citations,"answer_state":state,
            "limitations":"citation ID validity does not replace source review and temporal correctness"}
