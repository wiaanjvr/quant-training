import math
import re

from scipy import stats

from qcheck import check, expect, short

Z = stats.norm.ppf
FIELDS = {"hypothesis": "text", "null_hypothesis": "text", "mechanism": "text", "universe": "text", "signal": "text",
          "failure": "text", "alpha_source": ("risk", "behaviour", "structure"), "expected_sign": ("positive", "negative"),
          "statistic": ("mean information coefficient", "quintile spread", "Fama-MacBeth coefficient"),
          "sided": ("one-sided", "two-sided"), "alpha": "number", "variations": "number", "months": "number",
          "ic_sd_assumed": "number", "power": "number", "hurdle_t": "number", "detectable_ic": "number"}


def ref(m, n, sd, alpha=0.05, power=0.8, sided="two-sided"):
    h = Z(1 - alpha / m / (2 if sided == "two-sided" else 1))
    return h, (h + Z(power)) * sd / math.sqrt(n)


def numbers(s, *args, **kwargs):
    got = s.call("plan_numbers", *args, **kwargs)
    expect.true(isinstance(got, dict) and {"hurdle_t", "detectable_ic"} <= set(got),
                f"`plan_numbers` should return a dict with \"hurdle_t\" and \"detectable_ic\", but it returned {short(got)}.")
    return got


@check("plan_numbers: the two-sided hurdle and the detectable IC", concept="qr.preregistration",
       feedback="Bonferroni: each variation at alpha / variations, split between two tails. The detectable IC is "
       "(hurdle + z for the power) x ic_sd / sqrt(months).")
def two_sided(s):
    got = numbers(s, 10, 65, 0.05)
    h, d = ref(10, 65, 0.05)
    expect.close(got["hurdle_t"], h, kind="closed_form", what='plan_numbers(10, 65, 0.05)["hurdle_t"]')
    expect.close(got["detectable_ic"], d, kind="closed_form", what='plan_numbers(10, 65, 0.05)["detectable_ic"]')


@check("plan_numbers: a one-sided plan", category="edge", concept="stat.null_alternative",
       feedback="A one-sided test puts the whole of alpha / variations in one tail, so its hurdle is lower.")
def one_sided(s):
    got = numbers(s, 4, 120, 0.04, alpha=0.01, power=0.9, sided="one-sided")
    h, d = ref(4, 120, 0.04, 0.01, 0.9, "one-sided")
    expect.close(got["hurdle_t"], h, kind="closed_form", what='plan_numbers(4, 120, 0.04, alpha=0.01, power=0.9, sided="one-sided")["hurdle_t"]')
    expect.close(got["detectable_ic"], d, kind="closed_form", what='plan_numbers(4, 120, 0.04, alpha=0.01, power=0.9, sided="one-sided")["detectable_ic"]')


@check("FINDINGS holds the whole plan", concept="qr.research_hypothesis",
       feedback="Every key the brief lists, with the kinds it lists: sentences, one of the allowed words, or numbers.")
def shape(s):
    s.findings(FIELDS)


@check("The plan's settings are possible ones", category="edge", concept="qr.preregistration",
       feedback="The firm's level is 5% or stricter; variations are a whole number of at least one; power is between "
       "0.5 and 0.99; the IC standard deviation is positive; the sample is the database's 65 formation months.")
def settings(s):
    f = s.findings(FIELDS)
    expect.true(0 < f["alpha"] <= 0.05, f'`FINDINGS["alpha"]` is {f["alpha"]}: the firm tests at 5% or stricter.')
    expect.true(f["variations"] >= 1 and float(f["variations"]).is_integer(),
                f'`FINDINGS["variations"]` is {f["variations"]}: count the versions you will try, a whole number.')
    expect.true(0.5 <= f["power"] <= 0.99, f'`FINDINGS["power"]` is {f["power"]}: choose between 0.5 and 0.99.')
    expect.true(f["ic_sd_assumed"] > 0, '`FINDINGS["ic_sd_assumed"]` must be positive.')
    expect.true(f["months"] == 65, f'`FINDINGS["months"]` is {f["months"]}: the database has 65 formation months.')


@check("The hurdle follows from the plan's own level, variations and sides", concept="stat.multiple_testing",
       feedback="Compute the hurdle from the plan's alpha, variations and sidedness, not from a habit of 1.96.")
def hurdle_consistent(s):
    f = s.findings(FIELDS)
    h, _ = ref(f["variations"], f["months"], f["ic_sd_assumed"], f["alpha"], f["power"], f["sided"])
    expect.close(f["hurdle_t"], h, kind="numerical", what='FINDINGS["hurdle_t"]')


@check("The detectable IC follows from the plan", concept="stat.power",
       feedback="Use the plan's hurdle, power, assumed IC standard deviation and months.")
def detectable_consistent(s):
    f = s.findings(FIELDS)
    _, d = ref(f["variations"], f["months"], f["ic_sd_assumed"], f["alpha"], f["power"], f["sided"])
    expect.close(f["detectable_ic"], d, kind="numerical", what='FINDINGS["detectable_ic"]')


@check("report.md: the plan in six sections, with its numbers", concept="qr.preregistration",
       feedback="Write report.md from your code with sections headed Hypothesis, Mechanism, Data, Test, Failure and "
       "Limitations (20 words each at least), stating the hurdle, the detectable IC and the months from the computed values.")
def report(s):
    f = s.findings(FIELDS)
    s.report(["Hypothesis", "Mechanism", "Data", "Test", "Failure", "Limitations"], min_words=20)
    s.expect_figures_reported({"the hurdle": f["hurdle_t"], "the smallest detectable IC": f["detectable_ic"],
                               "the number of months": f["months"]})


@check("Hidden check", hidden=True, category="correctness", concept="qr.preregistration",
       feedback="A hidden check calls plan_numbers with a single variation and with many: the hurdle must use "
       "alpha / variations, and the detectable IC must shrink with the square root of the months.")
def hidden_numbers(s):
    for args, kwargs in (((1, 36, 0.06), {}), ((50, 240, 0.03), {"power": 0.95}), ((7, 100, 0.05), {"alpha": 0.02, "sided": "one-sided"})):
        got = numbers(s, *args, **kwargs)
        h, d = ref(*args, **kwargs)
        expect.close(got["hurdle_t"], h, kind="closed_form", what="plan_numbers(...)[\"hurdle_t\"]")
        expect.close(got["detectable_ic"], d, kind="closed_form", what="plan_numbers(...)[\"detectable_ic\"]")


@check("Hidden check", hidden=True, category="quality", concept="qr.preregistration",
       feedback="The plan must be written without opening any data: no file, database or data frame is read.")
def no_data(s):
    banned = r"read_csv|read_parquet|read_sql|sqlite3|read_excel|read_json|loadtxt|genfromtxt|np\.load\("
    expect.true(not re.search(banned, s.source), "Your code reads data. The plan comes before the data.")
