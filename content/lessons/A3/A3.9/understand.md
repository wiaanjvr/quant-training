# Matplotlib: charts an investment committee can read

Eleanor sent a chart back. It showed the Core Equity model against the index for October alone, on a y-axis
running from 110 to 117. The model's line slid from the top of the panel to the bottom, and the committee
spent twenty minutes on a collapse. Over three years the model ended **2.0% behind** the index. A chart is an
argument made with scales: the scales decide what the reader believes before they read a single number.

## Figures and axes

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(growth.index, growth["Core Equity"], label="Core Equity")
ax.plot(growth.index, growth["Index"], label="Index")
ax.set_title("Growth of 100, price return in USD")
ax.set_ylabel("Value of 100 invested (USD)")
ax.legend()
```

A **Figure** is the page. An **Axes** is one panel on it, with its own x and y scales, title and labels.
Every drawing call above is a method of `ax`, so it is always clear which panel it changes. `plt.plot(...)`
draws on "the current axes", which is fine for a quick look and ambiguous inside a function with three panels.
A function that draws a chart should `return fig`: whoever calls it can then save it, or test it.

| Method | Draws | Use it for |
|---|---|---|
| `ax.plot(x, y, label=...)` | a line | levels through time |
| `ax.bar(x, heights, width, label=...)` | rectangles from a baseline | values per period or per category |
| `ax.fill_between(x, y, 0)` | the area between a curve and zero | drawdown, "how deep, for how long" |
| `ax.axhline(100)` | a horizontal reference line | the base, or the line of no difference |
| `ax.set_yscale("log")` | a logarithmic axis | growth over long periods |

## Several panels, one time axis

```python
fig, (top, bottom) = plt.subplots(2, 1, sharex=True, height_ratios=[2, 1])
```

`subplots(2, 1)` stacks two Axes and returns them as an array, unpacked here into `top` and `bottom`.
`sharex=True` gives them one x scale, so a date sits at the same horizontal position in both panels and the
reader can run a finger from a fall in the growth line straight down to the drawdown it caused.
`sharey=True` does the same for the y scale; use it when two panels must be compared like with like, such as
two clients' drawdowns side by side.

## Growth of 100

Two series that start at different levels (a share at 40.48, an index at 1,000) cannot be compared by eye.
Rebase both to a common starting value:

$$G_t = 100 \times \frac{P_t}{P_0}$$

where $P_0$ is the level on the first day and $P_t$ the level on day $t$. Both lines now start at 100, and a
reading of 111.6 means "up 11.6% since the start". That is compounding (A1.1) drawn as a line: $G_t / 100$ is
the growth factor.

A basket **bought once and held** is worth the weighted sum of its holdings' growth of 100, using the weights
on the day it was bought:

$$G^{\text{model}}_t = \sum_i w_i \, G^{(i)}_t$$

Its weights then drift as prices move. A portfolio **rebalanced every day** back to $w_i$ is a different
portfolio, and compounds the weighted daily returns instead: $100 \prod_t \big(1 + \sum_i w_i r_{i,t}\big)$.
Draw the one that was actually held.

These prices carry no ex-dividend drop and the index excludes dividends, so the lines are **price return**,
and the chart should say so.

To show how far one line is ahead of the other, draw the **relative performance** in percent:
$100 \times (G^{\text{model}}_t / G^{\text{index}}_t - 1)$. At the end of October 2026 it is $-2.0\%$. The gap
in points, $111.6 - 114.0 = -2.3$, is a different number; say which one you mean.

## Drawdown, on the data you have

$$D_t = \frac{P_t}{\max_{s \le t} P_s} - 1$$

In pandas that is `levels / levels.cummax() - 1` (A1.4 and A3.5). It is zero at every new high and negative
otherwise. Draw it as a filled area down from zero, in percent, so the depth and the length of each fall are
both visible. Measure it on the data you have: on daily closes the model's worst fall is $-21.4\%$; on
month-end values (`resample("ME").last()`) it is $-15.6\%$, because the trough came in the middle of a month.
Coarser data can hide a fall; it can never add one.

## Honest scales

| Chart | Rule |
|---|---|
| Bars | Length encodes the value, so the axis starts at zero. Always. |
| Lines of levels | Position encodes the value. Zero is not required, but show the common base (100) and the whole period, not a window chosen for drama. |
| Relative performance | Draw the zero line: it is the line of "no difference". |
| Long histories | A log scale, on which equal heights mean equal percentage changes. |

On a 110 to 117 axis a 2% lag fills the panel. On an axis that includes 100 and covers three years, it is
visible and in proportion. Better still, plot the difference itself: a line ending at $-2.0\%$ beside a zero
line is the most honest picture of a small lag there is.

Over three years linear and log axes look much the same. Over thirty years at 7% a year, a linear axis
squashes the first decades against the floor: a 20% fall in 1998 is invisible, and the same fall in 2024 looks
like a cliff. On a log axis both are the same height, because both are the same loss to the person living
through it.

## Precision the data has

Prices are quoted to the cent, so growth of 100 is meaningful to about one decimal place. Write 111.6, not
111.629676; write $-21.4\%$, not $-21.358\%$. Use `f"{value:.1f}"` in titles and `ax.bar_label(bars,
fmt="%.1f")` on bars. Extra digits do not add accuracy; they add a claim the data cannot support, and they
make the committee read noise.

## The caveat

A fair chart of the past is still only the past: three years, one bear market. The relative line stood at
about $+14\%$ in January 2025 and $-14\%$ in November 2025, so the verdict depends heavily on where the chart
starts and ends. Put the period on the page, and never let a chart of what happened be read as a forecast of
what will.
