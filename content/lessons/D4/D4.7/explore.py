import numpy as np


rows = np.array([[0., 0.], [1., 2.], [2., 3.]])
parameter = 2
def calculate(value):
    mean = rows.mean(axis=0); u, s, vt = np.linalg.svd(rows - mean, full_matrices=False)
    rebuilt = (u[:, :value] * s[:value]) @ vt[:value] + mean
    return np.sqrt(((rows - rebuilt) ** 2).sum(axis=1)).tolist()
result = calculate(parameter)
sensitivity = calculate(2)
limitation = ""
