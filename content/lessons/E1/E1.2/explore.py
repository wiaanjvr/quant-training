features = [1.0, -2.0]
weights = [0.7, -0.4]
score = sum(x * w for x, w in zip(features, weights)) + 0.2
loss = (score - 0.5) ** 2
print(round(score, 2), round(loss, 3))
