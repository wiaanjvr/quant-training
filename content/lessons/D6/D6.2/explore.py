import numpy as np

weights = np.array([.25,.25,.25,.25])
errors = np.array([0,1,0,1], dtype=bool)
parameter = .5
def calculate(error_rate):
    if not 0 < error_rate < 1: raise ValueError
    alpha=.5*np.log((1-error_rate)/error_rate); updated=weights*np.exp(alpha*np.where(errors,1,-1)); return (updated/updated.sum()).tolist()
result = calculate(parameter)
sensitivity = calculate(.4)
limitation = ""
