def q_update(current, reward, next_values, alpha=0.2, discount=0.95, terminal=False):
    """Q update with explicit validation."""
    if not next_values and not terminal: raise ValueError("next_values are required for a non-terminal transition")
    if not 0 < alpha <= 1 or not 0 <= discount <= 1: raise ValueError("alpha and discount are invalid")
    bootstrap=0.0 if terminal else float(discount)*max(next_values)
    target=float(reward)+bootstrap; td=target-float(current); updated=float(current)+float(alpha)*td
    return {"target":target,"td_error":td,"updated":updated,"bootstrap":bootstrap}

example_args = (1, 0.4, [0.8, 1.2], 0.2, 0.95)

print("Demo loaded. The function runs, but no experiment variables have been created.")
