import numpy as np

series = np.array([3., 4., 7., 4., 5., 8.])
parameter = 1

def calculate(p):
    if p < 1: raise ValueError('period')
    return [series[t] - series[t-p] for t in range(p, len(series))]
result = calculate(parameter)
sensitivity = calculate(1)
limitation = ''
