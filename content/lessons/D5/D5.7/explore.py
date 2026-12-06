import numpy as np

series = np.array([1., 2., 3., 4., 5.])
parameter = 0

def calculate(lag):
    if lag < 1: raise ValueError
    return [[series[i-lag]] for i in range(lag,len(series))]
try: result = calculate(parameter)
except ValueError: result = None
sensitivity = calculate(2)
limitation = ''
