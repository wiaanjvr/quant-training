def regularised_tree_gain(g_left, h_left, g_right, h_right, l2=0.0, gamma=0.0):
    """Calculate a second-order boosted-tree split gain."""
    import math
    gl, hl, gr, hr, penalty, minimum = map(float, (g_left, h_left, g_right, h_right, l2, gamma))
    if not all(math.isfinite(value) for value in (gl, hl, gr, hr, penalty, minimum)) or min(hl, hr, penalty, minimum) < 0 or hl + hr + penalty <= 0:
        raise ValueError("gradients, Hessians and penalties are invalid")
    return .5 * (gl * gl / (hl + penalty) + gr * gr / (hr + penalty) - (gl + gr) ** 2 / (hl + hr + penalty)) - minimum
