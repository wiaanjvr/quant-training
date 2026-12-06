def review_q_update(q, reward, next_q, alpha, terminal=False):
    """Concept recall: rl.td_learning."""
    if not 0<alpha<=1: raise ValueError("alpha is invalid")
    target=float(reward)+(0 if terminal else .9*float(next_q)); error=target-float(q)
    return {"target":target,"td_error":error,"updated":float(q)+float(alpha)*error}
