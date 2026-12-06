import numpy as np

distances = np.array([[0., .2, .8], [.2, 0., .7], [.8, .7, 0.]])
cut = 0.1
with_graph = distances < cut

parameter = cut
def calculate(value):
    if value <= 0: raise ValueError("cut must be positive")
    return (distances <= value).tolist()
result = calculate(parameter)
sensitivity = calculate(0.9)
limitation = ""
