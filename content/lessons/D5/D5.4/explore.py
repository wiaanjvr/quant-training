import numpy as np

series = np.array([10., 12., 11., 15.])
parameter = 1.0

def calculate(alpha):
    if not 0 <= alpha <= 1: raise ValueError
    level = series[0]
    for value in series[1:]: level = alpha * value + (1-alpha) * level
    return float(level)
result = calculate(parameter)
sensitivity = calculate(0.0)
limitation = ''
