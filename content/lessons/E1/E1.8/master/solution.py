def weight_storage(parameters, bits):
    if not isinstance(parameters,int) or isinstance(parameters,bool) or parameters<=0 or bits not in (4,8,16,32):
        raise ValueError("positive parameters and 4, 8, 16 or 32 bits required")
    return {"bytes":parameters*bits//8,"parameters":parameters,"bits":bits,
            "excludes":"runtime buffers, caches and adapter overhead"}

def compare_quantisation(parameters, base_bits, quantised_bits):
    base=weight_storage(parameters,base_bits); compact=weight_storage(parameters,quantised_bits)
    if base["bytes"]==0 or compact["bytes"]==0: raise ValueError("sizes must resolve to at least one byte")
    return {"base":base,"quantised":compact,"compression_ratio":base["bytes"]/compact["bytes"]}

def choose_adaptation(needs_current_evidence, needs_style_change, base_quality, quantised_quality, quality_threshold):
    if not isinstance(needs_current_evidence,bool) or not isinstance(needs_style_change,bool):
        raise ValueError("adaptation flags must be boolean")
    values=[base_quality,quantised_quality,quality_threshold]
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or not 0<=x<=1 for x in values):
        raise ValueError("quality scores must be in [0, 1]")
    method="retrieve" if needs_current_evidence else ("fine_tune" if needs_style_change else "prompt")
    return {"method":method,"ship_quantised":quantised_quality>=quality_threshold,
            "base_quality":base_quality,"quantised_quality":quantised_quality,
            "limitations":"adaptation and compression require held-out task and safety evidence"}
