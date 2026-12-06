from math import sqrt
def cosine(a, b):
    denominator = sqrt(sum(x*x for x in a)) * sqrt(sum(x*x for x in b))
    return sum(x*y for x, y in zip(a, b)) / denominator

query = [1.0, 0.2]
notes = {"A": [0.9, 0.2], "B": [-1.0, 0.0]}
scores = {name: cosine(query, vector) for name, vector in notes.items()}
print(scores)
