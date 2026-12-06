candidate = [1, 1, 0, 1, 1]
baseline = [1, 0, 0, 1, 0]
differences = [a-b for a,b in zip(candidate, baseline)]
mean_gap = sum(differences) / len(differences)
print(mean_gap, sum(candidate)/len(candidate))
