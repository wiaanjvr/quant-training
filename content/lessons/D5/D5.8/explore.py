import numpy as np

values = np.array([0.1, 0.2, 1.5, 1.8])
parameter = 5.0

def calculate(threshold):
    if threshold <= 0: raise ValueError
    cumulative = 0.; alerts=[]
    for i,value in enumerate(values):
        cumulative=max(0.,cumulative+value-0.2)
        if cumulative>threshold: alerts.append(i)
    return alerts
result = calculate(parameter)
sensitivity = calculate(1.0)
limitation = ''
