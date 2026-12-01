from qcheck import CheckFailed, check, expect, short

REPORTED = {2022: 41.0, 2023: 38.5, 2024: 35.2, 2025: 44.9}
ADJUSTMENTS = {2022: {"restructuring": 6.0}, 2023: {"restructuring": 7.5, "impairment": 4.0},
               2024: {"restructuring": 8.1}, 2025: {"restructuring": 6.4, "disposal gain": -9.3}}


def result_of(s, *args, **kwargs):
    out = s.call("honest_adjusted", *args, **kwargs)
    if not isinstance(out, dict):
        raise CheckFailed(f"`honest_adjusted(...)` should return a dict of year to profit; it returned {short(out)}.")
    return out


def same(out, want, what):
    expect.true(sorted(out) == sorted(want), f"`{what}` should have the years {sorted(want)}; it has {sorted(out)}.")
    for year, value in want.items():
        expect.close(out[year], value, tol=1e-9, what=f"{what}[{year}]")


@check("Recurring restructuring stays in; the write-down and the gain come out", concept="fin.one_offs",
       feedback="Restructuring appears in four years, so it is a recurring cost and is not added back. The impairment "
       "(one year) is added back and the disposal gain (one year) taken out.")
def holding(s):
    same(result_of(s, REPORTED, ADJUSTMENTS), {2022: 41.0, 2023: 42.5, 2024: 35.2, 2025: 35.6}, "honest_adjusted(reported, adjustments)")


@check("The recurring threshold is a parameter", concept="fin.one_offs",
       feedback="With `recurring=5`, nothing in four years of data recurs often enough, so every item is adjusted for.")
def threshold(s):
    same(result_of(s, REPORTED, ADJUSTMENTS, recurring=5), {2022: 47.0, 2023: 50.0, 2024: 43.3, 2025: 42.0},
         "honest_adjusted(reported, adjustments, recurring=5)")


@check("Years without adjustments, and items counted by years not by amounts", category="edge", concept="fin.one_offs",
       feedback="Every year in `reported` appears in the result, unchanged if it has no adjustments. An item recurs "
       "when it appears in enough different years, whatever its size.")
def edges(s):
    reported = {2023: 10.0, 2024: 12.0, 2025: 9.0}
    adjustments = {2023: {"legal": 1.0}, 2025: {"legal": 0.5, "relocation": 2.0}}
    same(result_of(s, reported, adjustments, recurring=2), {2023: 10.0, 2024: 12.0, 2025: 11.0},
         "honest_adjusted(...) with a quiet year")
