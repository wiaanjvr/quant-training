def review_inverted_dropout(values, mask, keep_probability):
    """Concept recall: dl.dropout."""
    if len(values)!=len(mask) or not values or not 0<keep_probability<=1: raise ValueError("dropout inputs are invalid")
    kept=[float(v)*float(bool(m))/float(keep_probability) for v,m in zip(values,mask)]
    return {"training":kept,"kept":sum(bool(m) for m in mask),"expected_scale":1.0/keep_probability}
