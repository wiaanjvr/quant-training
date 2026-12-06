import numpy as np

n = 10
parameter = 3

def calculate(test):
    if test < 1: raise ValueError
    return list(range(0, n - 5 - test + 1, test))
result = calculate(parameter)
sensitivity = calculate(2)
limitation = ''
