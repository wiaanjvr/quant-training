import numpy as np

predictions = np.array([[0., 1.], [2., 3.], [4., 5.]])
parameter = 2
def calculate(n):
    if n < 1 or n > len(predictions): raise ValueError
    return predictions[:n].mean(axis=0).tolist()
result = calculate(parameter)
sensitivity = calculate(1)
limitation = ""
