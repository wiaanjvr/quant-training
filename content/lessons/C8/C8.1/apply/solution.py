"""The founder research plan, written before any data is opened."""
from scipy import stats


def plan_numbers(variations, months, ic_sd, alpha=0.05, power=0.8, sided="two-sided"):
    """The Bonferroni hurdle for `variations` tests and the smallest true mean IC the sample detects at it."""
    tail = alpha / variations / (2 if sided == "two-sided" else 1)
    hurdle = float(stats.norm.ppf(1 - tail))
    detectable = (hurdle + stats.norm.ppf(power)) * ic_sd / months ** 0.5
    return {"hurdle_t": hurdle, "detectable_ic": float(detectable)}


VARIATIONS, MONTHS, IC_SD, ALPHA, POWER, SIDED = 6, 65, 0.05, 0.05, 0.8, "two-sided"
numbers = plan_numbers(VARIATIONS, MONTHS, IC_SD, ALPHA, POWER, SIDED)

FINDINGS = {
    "hypothesis": "Companies whose founding families own more of them earn higher returns over the following month "
                  "than comparable companies whose families own less.",
    "null_hypothesis": "The mean monthly information coefficient between the founding family's published stake and the "
                       "next month's return is zero.",
    "mechanism": "Behaviour: owners with their own wealth at stake take long-term decisions that the market underrates. "
                 "If instead the premium is a reward for the size and fragility of founder companies, it is risk, and "
                 "it should vanish once size and value are controlled for.",
    "alpha_source": "behaviour",
    "universe": "Every company listed at each month end from May 2021 to September 2026 with a market cap and published "
                "founder data, including companies that later delisted, with their delisting returns.",
    "signal": "The founding family's stake as published on or before each month end, winsorised and compared within "
              "sector; companies with no family stake are not scored.",
    "expected_sign": "positive",
    "statistic": "mean information coefficient",
    "sided": SIDED,
    "alpha": ALPHA,
    "variations": VARIATIONS,
    "months": MONTHS,
    "ic_sd_assumed": IC_SD,
    "power": POWER,
    "hurdle_t": numbers["hurdle_t"],
    "detectable_ic": numbers["detectable_ic"],
    "failure": f"The primary signal's mean IC has a Newey-West t below {numbers['hurdle_t']:.2f}, or the premium "
               "disappears once size, value and quality are controlled for. Either means the hypothesis is not supported.",
}

report = f"""# Research plan: founders and returns

## Hypothesis
{FINDINGS['hypothesis']} The null hypothesis is that the mean monthly information coefficient is zero, tested
{SIDED} at an overall level of {ALPHA:.0%}.

## Mechanism
{FINDINGS['mechanism']} The plan therefore also reports the signal after neutralising it against the firm's known size,
value and quality tilts.

## Data
{FINDINGS['universe']} Founder data is joined on its publication date, never on the date it became true. There are
{MONTHS} formation months.

## Test
The statistic is the mean information coefficient over {MONTHS} months with a Newey-West t-statistic. The plan allows
{VARIATIONS} variations (weighting, sector comparison, ranks against z-scores), so each must clear a hurdle of
|t| > {numbers['hurdle_t']:.2f}. With an assumed IC standard deviation of {IC_SD} and {POWER:.0%} power, the smallest
mean IC the test can detect is {numbers['detectable_ic']:.4f}.

## Failure
{FINDINGS['failure']}

## Limitations
An IC below {numbers['detectable_ic']:.4f} could be real and still be missed, so a failure to find a premium is not proof
that none exists. The IC standard deviation is an assumption until the data is opened. Sixty-five months is one short
period of one simulated market; any result describes it, not the future.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
