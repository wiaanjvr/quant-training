# Seaborn and Plotly: distributions and interactive views

Someone told the investment committee that Healthcare was the dearest sector in the market, at an average of
41 times earnings at the end of 2024. Tobias checked: the median was 23 times, and one company did most of the
work. A sector is a handful of companies, and a single average hides which of them is doing the talking. His question is about a **distribution**: what does each sector look like, company by
company, and when a dot sits out on its own, who is it?

## Multiples, computed properly

| Measure | Formula | Unit |
|---|---|---|
| Market capitalisation | close $\times$ shares in issue | millions of the listing currency |
| P/E | market cap / net income (the same as price / EPS) | times, written `x` |
| Enterprise value (EV) | market cap + debt $-$ cash | millions |
| EV/EBITDA | EV / EBITDA | times |

Four decisions make these numbers honest.

- **Currency.** Both sides of each ratio are in the listing currency, so the currency cancels: Amberley
  Mining's P/E in rand is directly comparable with Aldermoor's in dollars. No exchange rate is needed.
- **Dates.** A multiple divides a price on one date by earnings for one fiscal year. *Trailing* means
  today's close over the last reported year. A multiple "at the end of FY2024" uses the close on 31 December
  2024, but FY2024's earnings were published months later: it describes the year, and nobody could have
  known it on that date.
- **What the data lacks.** `fundamentals.csv` has debt but no cash balance, so here EV is market cap plus
  gross debt. That overstates EV for cash-rich companies; say so on anything you publish.
- **When a multiple means nothing.** A company with a loss has a negative P/E, which is not "cheap": it is
  not meaningful (analysts write *n.m.*). Zero earnings divide by zero and give `inf`. Negative EBITDA is the
  same story. For banks and insurers, debt is raw material rather than financing and EBITDA is an
  approximation (the dataset notes say so), so EV/EBITDA is not used for Financials at all.

```python
pe = (market_cap / net_income).where(net_income > 0)    # NaN for losses and for zero
```

Mark them `NaN` deliberately, then **count** them: "54 companies, 6 not meaningful" is part of the answer.

## Seaborn draws on matplotlib

Seaborn turns a DataFrame into a statistical chart in one call, on an ordinary matplotlib Axes, so everything
from A3.9 still applies: `ax.set_xlabel`, `ax.set_title`, `return fig`. It prefers **long** data: one row per
observation, one column per variable. `melt` (A3.5) gets you there:

```python
long = table.melt(id_vars=["sector"], value_vars=["pe", "ev_ebitda"], var_name="multiple", value_name="value")
```

```python
import seaborn as sns

fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.5))
sns.histplot(table["pe"].dropna(), bins=12, kde=True, ax=left)
order = table.groupby("sector")["pe"].median().sort_values(ascending=False).index
sns.boxplot(data=table, x="pe", y="sector", order=order, showfliers=False, ax=right)
sns.stripplot(data=table, x="pe", y="sector", order=order, color="#E9E3D5", size=4, ax=right)
```

## Five views of a distribution, and what each hides

| View | Shows | Hides |
|---|---|---|
| `histplot` | shape, clusters, gaps | depends on the bins; with 54 companies a bin holds a handful |
| `kdeplot` | a smooth shape | invents values: it puts density below zero for a P/E that cannot be negative, and smooths over gaps |
| `boxplot` | median, quartiles, whiskers at $1.5 \times$ IQR (the A3.7 rule) | how many points there are; two clusters look like one box |
| `violinplot` | a smoothed shape per group | with six companies per sector it is mostly the smoother's imagination |
| `stripplot` | every company | nothing, which is why it belongs on top of a box when groups are small |

With six companies per sector, show the points.

## When a few values flatten everything

At the end of FY2024 Sable Therapeutics traded at about 120 times earnings, because its earnings had halved;
every other company sat between 3x and 38x. On a linear axis the bulk is squeezed into the left fifth of the
chart and every difference that matters disappears. The choices:

- **A log scale** (`log_scale=True` in seaborn, `log_x=True` in Plotly). Multiples are ratios, so 10x to 20x
  is the same step as 20x to 40x, and the extremes stay on the chart.
- **Clip the axis** and state how many companies are off the scale. Fine on paper, but the outliers vanish.
- **Winsorise for display** (A3.7) and say so in the caption.

Never drop them silently. An extreme multiple is a company, and somebody will ask which one. Flag them with
the rule from A3.7, above $Q_3 + 1.5 \times \text{IQR}$ of the meaningful values, and look at each.

## Heatmaps for matrices

A correlation lies between $-1$ and $+1$, and 0 means "no linear relation", so the colour scale must say so:

```python
corr = returns.corr()
sns.heatmap(corr, vmin=-1, vmax=1, center=0, cmap="vlag", annot=True, fmt=".2f", ax=ax)
```

A **diverging** palette has a neutral colour at zero and a different hue for each sign. Left to itself,
seaborn stretches its colours from the smallest value present to the largest: if every correlation lies
between 0.36 and 1, then 0.36 is drawn in the colour at the far end of the scale, the colour a reader takes
for "no relation at all, or worse". That is a truncated axis, drawn in colour.

## Plotly: a chart you can ask questions of

```python
import plotly.express as px

fig = px.scatter(table.dropna(subset=["pe"]), x="pe", y="sector", color="sector",
                 hover_name="name", hover_data=["ticker"], log_x=True,
                 title="Trailing P/E by sector")
fig.update_layout(xaxis_title="P/E (x)")
fig.show()
```

A Plotly figure is an object too. `fig.data` holds the traces, one per colour group, each with its `x`, its
`y` and its `hovertext`; `fig.layout` holds the title and axes (`fig.layout.xaxis.type` is `"log"` here).
`hover_name` puts the company's name in bold when the pointer rests on its dot, and `hover_data` adds lines
beneath it. Matplotlib makes the committee's printed pack; Plotly is for research, when the question is
"who is that?".

## The caveat

A multiple is one price over one year's accounting. A high P/E may be an expensive share or a terrible year
for earnings, as Sable's was; a low one may be a bargain or a business in decline. Leaving out the
loss-makers makes a sector look cheaper than it is, because the companies earning least are exactly the ones
removed. The chart tells Tobias where to look. It does not tell him what to buy.
