def weight_storage(parameters, bits):
    if not isinstance(parameters,int) or isinstance(parameters,bool) or parameters<=0 or bits not in (4,8,16,32):
        raise ValueError("positive parameters and 4, 8, 16 or 32 bits required")
    return {"bytes":parameters*bits//8,"parameters":parameters,"bits":bits,
            "excludes":"runtime buffers, caches and adapter overhead"}

def compare_quantisation(parameters, base_bits, quantised_bits):
    base=weight_storage(parameters,base_bits); compact=weight_storage(parameters,quantised_bits)
    if base["bytes"]==0 or compact["bytes"]==0: raise ValueError("sizes must resolve to at least one byte")
    return {"base":base,"quantised":compact,"compression_ratio":base["bytes"]/compact["bytes"]}
