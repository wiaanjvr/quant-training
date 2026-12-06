def review_learning_rate_step(parameter, gradient, learning_rate, momentum=0.0):
    """Concept recall: dl.universal_approximation."""
    if learning_rate<=0: raise ValueError("learning rate must be positive")
    velocity=float(momentum)*float(parameter)-float(learning_rate)*float(gradient); updated=float(parameter)-float(learning_rate)*float(gradient)
    return {"sgd":updated,"momentum_signal":velocity,"gradient_norm":abs(float(gradient))}
