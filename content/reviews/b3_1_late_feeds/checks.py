import math

from qcheck import check, expect

FEEDS = [0.02, 0.01, 0.03, 0.015]
CLEAN_NIGHT = 0.98 * 0.99 * 0.97 * 0.985   # every feed on time: the product of the complements


@check("At least one of the four feeds late: about 0.0730", concept="prob.complement_union",
       feedback="Adding the four probabilities counts a night with two late feeds twice. Count the complement: "
       "the chance that every feed is on time.")
def any_late(s):
    expect.close(s.call("p_any_late", FEEDS), round(1 - CLEAN_NIGHT, 12), kind="closed_form", what="p_any_late(FEEDS)")


@check("A clean five-night week: about 0.6845", concept="prob.complement_union",
       feedback="A clean run needs a clean night, every night. With unconnected nights that is the chance of a clean "
       "night multiplied by itself once per night.")
def clean_week(s):
    expect.close(s.call("p_clean_run", FEEDS, 5), round(CLEAN_NIGHT**5, 12), kind="closed_form", what="p_clean_run(FEEDS, 5)")
    expect.close(s.call("p_clean_run", FEEDS, 20), math.exp(20 * math.log(CLEAN_NIGHT)), kind="closed_form",
                 what="p_clean_run(FEEDS, 20)")


@check("A feed that is never late changes nothing, and no nights is a certain clean run", category="edge",
       concept="prob.complement_union",
       feedback="An event with probability 0 contributes a factor of 1 to the chance that nothing goes wrong. Over "
       "zero nights nothing can go wrong, so the clean run is certain.")
def edges(s):
    expect.close(s.call("p_any_late", FEEDS + [0.0]), round(1 - CLEAN_NIGHT, 12), kind="closed_form",
                 what="p_any_late(FEEDS + [0.0])")
    expect.close(s.call("p_clean_run", FEEDS, 0), 1.0, kind="closed_form", what="p_clean_run(FEEDS, 0)")
    expect.close(s.call("p_any_late", [0.25]), 0.25, kind="closed_form", what="p_any_late([0.25])")
