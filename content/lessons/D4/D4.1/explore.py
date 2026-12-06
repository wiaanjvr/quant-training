import numpy as np

points = np.array([[0.0, 0.0], [0.0, 2.0], [10.0, 10.0], [10.0, 12.0]])
centres = np.array([[0.0, 0.0], [10.0, 10.0]])
k = 1
labels = np.zeros(len(points), dtype=int)
labels = np.argmin(((points[:, None, :] - centres[:k, None]) ** 2).sum(axis=2), axis=1)

parameter = k
def calculate(value):
    if value < 1 or value > len(points): raise ValueError("invalid k")
    return np.argmin(((points[:, None, :] - centres[:value, None]) ** 2).sum(axis=2), axis=1).tolist()
result = calculate(parameter)
sensitivity = calculate(parameter)
limitation = ""
