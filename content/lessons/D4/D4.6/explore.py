import numpy as np


path_lengths = np.array([8., 7.5, 2.])
parameter = 10.0
def calculate(value):
    return (2.0 ** (-path_lengths / value)).tolist()
result = calculate(parameter)
sensitivity = calculate(4.0)
limitation = ""
