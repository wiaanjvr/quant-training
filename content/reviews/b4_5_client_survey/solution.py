def holm_survivors(results, alpha=0.05):
    """Questions surviving Holm's step-down procedure at family-wise error rate alpha, alphabetically."""
    kept = []
    for k, (question, p) in enumerate(sorted(results.items(), key=lambda item: item[1])):
        if p > alpha / (len(results) - k):
            break
        kept.append(question)
    return sorted(kept)


survey = {"fees": 0.004, "reporting": 0.031, "meetings": 0.0003, "online access": 0.012, "adviser contact": 0.21,
          "tax support": 0.047, "investment range": 0.38, "responsiveness": 0.0021, "statements": 0.66, "events": 0.09,
          "succession planning": 0.008, "overall": 0.15}
print(holm_survivors(survey))
