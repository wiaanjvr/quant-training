import numpy as np


original = np.array([[0., 0.], [0., 1.], [10., 10.], [11., 10.]])
embedded = np.array([[0., 0.], [0., 2.], [10., 10.], [11., 11.]])
parameter = 3
def calculate(value):
    return [list(np.argsort(((original - original[i]) ** 2).sum(axis=1))[1:value + 1]) for i in range(len(original))]
result = calculate(parameter)
sensitivity = calculate(1)
limitation = ""
