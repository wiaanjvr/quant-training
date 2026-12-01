# Sensitivity and scenario analysis

The Okafor Family Trust holds Aldermoor Systems, and research's DCF values the shares at about USD 79
against a price of 66.43. Eleanor will not ask whether 79 is right. She will ask what has to be true for the
family to lose money from here. That question cannot be answered with one number. It needs the value as a
*function* of the assumptions, explored deliberately: which inputs matter, by how much, and which
combinations put the value below the price.

## One input at a time

A **one-way sensitivity** varies one assumption over a range and holds the others at the base case. For a
DCF the first candidates are the discount rate and the terminal growth rate, because the terminal value is
usually most of the value (C3.5) and both sit in its denominator:

$$
\text{TV}_N = \frac{\text{FCFF}_N\,(1 + g_\infty)}{r_{\text{WACC}} - g_\infty}.
$$

When $r_{\text{WACC}} - g_\infty$ is small, a change of half a percentage point in either moves the value by
far more than half a percent. Sensitivity is not symmetric either: the value rises faster as the gap
narrows than it falls as the gap widens.

## Two inputs at a time: the grid

A **two-way table** shows the value for every pair of two assumptions. NumPy builds it without a loop.
Give one input a column shape and the other a row shape, and broadcasting (A3.2) evaluates every
combination at once:

```python
import numpy as np
waccs = np.array([0.075, 0.085, 0.095])
growths = np.array([0.02, 0.03, 0.04])
r = waccs[:, None]        # shape (3, 1)
g = growths[None, :]      # shape (1, 3)
print((1 + g) / (r - g))  # shape (3, 3): a Gordon multiple for every pair
```

Write the DCF itself with array arithmetic, and the same function values one company or a grid of
assumptions. The sum over forecast years becomes a third axis: `t = np.arange(1, years + 1)`, then
`(1 + r[..., None]) ** t` has one more dimension than `r`, and `.sum(axis=-1)` removes it again. Cells where
$r_{\text{WACC}} \le g_\infty$ describe a perpetuity that never converges; they are not a large value, they
are no value, so set them to `NaN`.

A grid becomes readable as a **heatmap** (A3.10). For a question about losing money, centre a diverging
colour map on the price, so that every cell below it is visibly on the wrong side.

## Ranking the drivers

A **tornado** ranks assumptions by how far the value moves when each is pushed to the ends of a plausible
range, one at a time. For Aldermoor:

| Driver | Range | Value at low | Value at high | Swing (USD) |
|---|---|---|---|---|
| WACC | 7.5% to 9.5% | 96.99 | 66.00 | 30.99 |
| Terminal growth | 2% to 4% | 68.37 | 93.57 | 25.20 |
| EBITDA margin | 20% to 25% | 67.13 | 90.22 | 23.09 |
| Revenue growth | 3% to 9% | 69.73 | 88.54 | 18.81 |
| Capex, % of revenue | 3.5% to 5.5% | 84.79 | 72.56 | 12.23 |

The ranking tells research where to spend its time: one more point of confidence about the discount rate is
worth more than a week on capital expenditure. But it is only as good as the ranges. A range is a
judgement about how wrong each input could plausibly be, and a narrow range drawn for a hard-to-know input
hides the driver that matters most.

## Scenarios: assumptions that move together

One-way analysis moves one input while freezing the rest, which the world never does. A recession lowers
growth *and* squeezes margins *and* raises the cost of capital; a boom does the reverse. A **scenario** sets
every driver to values that belong to one coherent story:

| Scenario | Growth | Margin | Capex | WACC | $g_\infty$ | Value |
|---|---|---|---|---|---|---|
| Bear | 2% | 20% | 5.0% | 9.5% | 2.0% | 40.82 |
| Base | 6% | 22.5% | 4.5% | 8.5% | 3.0% | 78.68 |
| Bull | 8% | 24.5% | 4.5% | 8.0% | 3.5% | 115.31 |

Each scenario overrides only the drivers its story changes; the others stay at the base case. A bear case
with high growth and expanding margins is not pessimistic, only confused.

If the committee attaches probabilities, the probability-weighted value is
$\sum_s p_s V_s$, with $\sum_s p_s = 1$. It is usually *not* the base case value, because value is not a
straight-line function of its inputs.

## What has to be true

Eleanor's question has a precise answer: the set of assumptions for which the value per share is below the
price. In a grid it is the cells on the wrong side of the line; in a tornado it is the bars that cross the
price; in scenarios it is the stories that end below it. For Aldermoor, the family loses money if the
discount rate is 9.5% or more with everything else at base, or if all the bear-case assumptions arrive at
once. That is something a committee can argue about. "Worth 78.68" is not.

## The caveat

A sensitivity table shows how the value *responds*; it says nothing about how *likely* each cell is. The
corner of a grid where everything goes wrong is as large on the page as the centre, and a reader's eye is
drawn to the extremes. Ranges and scenarios are judgements, and the analysis is only as honest as the
person who chose them. Lesson C3.9 turns judgements about likelihood into a distribution.
