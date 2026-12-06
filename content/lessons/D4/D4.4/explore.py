import numpy as np


x = np.array([[0., 0.], [1., 2.], [2., 3.]])
def calculate(value):
    mean = x.mean(axis=0); u, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    return float(np.mean((x - ((u[:, :value] * s[:value]) @ vt[:value] + mean)) ** 2))
parameter = 2
result = calculate(parameter)
sensitivity = calculate(2)
limitation = ""
