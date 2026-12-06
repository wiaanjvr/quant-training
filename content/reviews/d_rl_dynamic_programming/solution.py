def review_bellman(reward, next_value, discount):
    """Concept recall: rl.dynamic_programming."""
    if not 0<=discount<=1: raise ValueError("discount is invalid")
    return {"backup":float(reward)+float(discount)*float(next_value),"immediate":float(reward)}
