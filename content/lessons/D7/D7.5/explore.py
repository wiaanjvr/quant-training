import math

def adam_step(parameter, first_moment, second_moment, gradient, step, learning_rate=0.01, beta1=0.9, beta2=0.999):
    """Adam step with explicit validation."""
    if step < 1 or learning_rate <= 0: raise ValueError("step must be at least one and learning rate positive")
    g=float(gradient); b1=float(beta1); b2=float(beta2)
    m=b1*float(first_moment)+(1-b1)*g; v=b2*float(second_moment)+(1-b2)*g*g
    mh=m/(1-b1**step); vh=v/(1-b2**step)
    value=float(parameter)-learning_rate*mh/(math.sqrt(vh)+1e-8)
    return {"parameter":value,"first_moment":m,"second_moment":v,"normalised_step":(float(parameter)-value)}

example_args = (0.5, 0, 0, 0.2, 1, 0.01)

print("Demo loaded. The function runs, but no experiment variables have been created.")
