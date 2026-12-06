def review_epsilon_choice(q_values, epsilon, random_draw):
    """Concept recall: rl.exploration."""
    if not q_values or not 0<=epsilon<=1 or not 0<=random_draw<=1: raise ValueError("exploration inputs are invalid")
    return {"exploit":max(range(len(q_values)),key=lambda i:q_values[i]),"explore":random_draw<epsilon,"count":len(q_values)}
