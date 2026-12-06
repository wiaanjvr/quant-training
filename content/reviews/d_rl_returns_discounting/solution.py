def review_discounted_return(rewards, discount):
    """Concept recall: rl.returns_discounting."""
    if not rewards or not 0<=discount<1: raise ValueError("return inputs are invalid")
    return {"total":sum(float(r)*float(discount)**i for i,r in enumerate(rewards)),"horizon":len(rewards)}
