def weight_storage(parameters, bits):
    if not isinstance(parameters,int) or isinstance(parameters,bool) or parameters<=0 or bits not in (4,8,16,32):
        raise ValueError("positive parameters and 4, 8, 16 or 32 bits required")
    return {"bytes":parameters*bits//8,"parameters":parameters,"bits":bits,
            "excludes":"runtime buffers, caches and adapter overhead"}
