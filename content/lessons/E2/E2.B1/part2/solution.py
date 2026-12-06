def e2_boss_evaluate_extract(candidate, expected, input_tokens, output_tokens):
    if not isinstance(candidate,list) or not isinstance(expected,list) or not candidate or len(candidate)!=len(expected): raise ValueError("paired lists required")
    if any(not isinstance(value,(int,float)) or isinstance(value,bool) or value<0 for value in (input_tokens,output_tokens)): raise ValueError("token counts required")
    matches=[a==b for a,b in zip(candidate,expected)]
    cost=(input_tokens*2+output_tokens*6)/1_000_000
    return {"accuracy":sum(matches)/len(matches),"failures":[i for i,value in enumerate(matches) if not value],
            "sample_size":len(matches),"cost_usd":cost,"prompt_version":"extract-v3"}
