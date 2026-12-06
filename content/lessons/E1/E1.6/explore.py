from math import exp
logits = [2.0, 1.0, 0.0]
def sample_probs(values, temperature):
    scaled = [x / temperature for x in values]
    shifted = [exp(x - max(scaled)) for x in scaled]
    return [x / sum(shifted) for x in shifted]

greedy = max(range(len(logits)), key=logits.__getitem__)
probs = sample_probs(logits, 0.7)
print(greedy, probs)
