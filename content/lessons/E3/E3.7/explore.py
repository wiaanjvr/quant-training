from math import log2
results = ["B", "X", "A", "C"]
relevant = {"A", "B"}
gains = {"A": 3, "B": 2, "C": 1}
k = 3
recall = len(set(results[:k]) & relevant) / len(relevant)
mrr = 1 / next(i for i, item in enumerate(results,1) if item in relevant)
dcg = sum(gains.get(item, 0) / log2(rank+1) for rank,item in enumerate(results[:k],1))
ideal = sum(value/log2(rank+1) for rank,value in enumerate(sorted(gains.values(), reverse=True)[:k],1))
ndcg = dcg / ideal
print(recall, mrr, ndcg)
