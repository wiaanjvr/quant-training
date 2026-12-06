def review_recurrent_state(values, carry):
    """Concept recall: dl.sequence_batching."""
    if not values: raise ValueError("sequence must not be empty")
    h=0.0; state=[]
    for x in values: h=float(carry)*h+float(x); state.append(h)
    return {"states":state,"final":h,"steps":len(state)}
