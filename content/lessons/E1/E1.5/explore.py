from math import exp, sqrt
def attention(query, keys, values):
    logits = [sum(x*y for x,y in zip(query,k))/sqrt(len(query)) for k in keys]
    peak = max(logits)
    exps = [exp(x-peak) for x in logits]
    weights = [x/sum(exps) for x in exps]
    return weights, [sum(w*v[j] for w,v in zip(weights, values))
                     for j in range(len(values[0]))]

weights, result = attention([1.,0.], [[1.,0.],[0.,1.]], [[2.],[6.]])
print(weights, result)
