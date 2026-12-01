from qcheck import check, expect, short

SURVEY = {"fees": 0.004, "reporting": 0.031, "meetings": 0.0003, "online access": 0.012, "adviser contact": 0.21,
          "tax support": 0.047, "investment range": 0.38, "responsiveness": 0.0021, "statements": 0.66, "events": 0.09,
          "succession planning": 0.008, "overall": 0.15}


def holm(results, alpha):
    ordered = sorted(results, key=results.get)
    kept = []
    for k, q in enumerate(ordered):
        if results[q] > alpha / (len(ordered) - k):
            break
        kept.append(q)
    return sorted(kept)


@check("The survey at 5%", concept="stat.multiple_testing",
       feedback="Holm compares the smallest p-value with alpha / 12, the next with alpha / 11, and so on, and stops at the "
       "first that fails, even if a later one would pass its own threshold.")
def survey(s):
    expect.equal(s.call("holm_survivors", SURVEY), holm(SURVEY, 0.05), what="holm_survivors(survey)")


@check("A stricter level", concept="stat.multiple_testing",
       feedback="Pass `alpha` into every threshold.")
def strict(s):
    expect.equal(s.call("holm_survivors", SURVEY, 0.01), holm(SURVEY, 0.01), what="holm_survivors(survey, 0.01)")


@check("Nothing survives when nothing is small enough", category="edge", concept="stat.multiple_testing",
       feedback="If even the smallest p-value fails its threshold, the procedure stops at once and returns an empty list.")
def none(s):
    expect.equal(s.call("holm_survivors", {"a": 0.02, "b": 0.03, "c": 0.5}), [], what="holm_survivors({'a': 0.02, 'b': 0.03, 'c': 0.5})")
