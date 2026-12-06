from math import sqrt
vectors = {"A": [1.0, 0.0], "B": [0.8, 0.6], "C": [-1.0, 0.0]}
query = [1.0, 0.1]
def cosine(a,b):
    return sum(x*y for x,y in zip(a,b)) / sqrt(sum(x*x for x in a)*sum(y*y for y in b))
scores = {key: cosine(query, value) for key,value in vectors.items()}
ranked = sorted(scores, key=scores.get, reverse=True)
print(ranked, scores)
