import math

def review_normalisation(values):
    """Concept recall: dl.batch_norm."""
    if len(values)<2: raise ValueError("at least two values are required")
    mean=sum(values)/len(values); var=sum((x-mean)**2 for x in values)/len(values); scale=math.sqrt(var+1e-5)
    return {"mean":mean,"variance":var,"normalised":[(float(x)-mean)/scale for x in values],"scale":scale}
