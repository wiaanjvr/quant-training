import numpy as np

series = np.array([0., 1., 0., 1., 0., 1.])
parameter = 0

def calculate(p):
    if p < 1 or p >= len(series): raise ValueError('lag')
    return float(np.corrcoef(series[p:], series[:-p])[0,1])
try: result = calculate(parameter)
except ValueError: result = None
sensitivity = calculate(2)
limitation = ''
