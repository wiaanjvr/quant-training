import numpy as np

returns = np.array([0., 0.02, -0.01])
parameter = 0.0

def calculate(beta):
    if beta < 0 or beta >= 0.9: raise ValueError
    omega, alpha, variance = .0001, .1, .0004
    for r in returns: variance = omega + alpha*r*r + beta*variance
    return float(variance)
result = calculate(parameter)
sensitivity = calculate(0.8)
limitation = ''
