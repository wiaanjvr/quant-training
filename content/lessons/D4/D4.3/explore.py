import numpy as np

points = np.array([[0., 0.], [.2, 0.], [5., 5.]])
eps = 0.1
neighbours = np.linalg.norm(points[:, None] - points[None, :], axis=2) <= eps
core = neighbours.sum(axis=1) >= 2

parameter = eps
def calculate(value):
    if value <= 0: raise ValueError
    neighbours = np.linalg.norm(points[:, None] - points[None, :], axis=2) <= value
    return neighbours.sum(axis=1).tolist()
result = calculate(parameter)
sensitivity = calculate(6.0)
limitation = ""
