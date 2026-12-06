import numpy as np

series = np.array([1., 1., 1., 1.])
parameter = 0

def calculate(p):
    if p < 1 or p >= len(series): raise ValueError
    return float(series[-1] + 0.5 * (series[-p] - series[-p-1]))
result = None
sensitivity = calculate(1)
limitation = ''
