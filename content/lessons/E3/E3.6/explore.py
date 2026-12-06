lexical = ["BRW-24", "BRW-23", "BREW"]
dense = ["BREW", "BRW-23", "BRW-24"]
def rrf_score(item, constant=60):
    return sum(1/(constant+ranking.index(item)+1) for ranking in [lexical,dense])
fused = sorted(set(lexical+dense), key=rrf_score, reverse=True)
print(fused)
