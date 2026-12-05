# Signal development and cross-sectional analysis

The point-in-time founder data is built. Sorted on the raw family stake, the fifth of family companies with the
largest stakes earned 11.4% a year and the fifth with the smallest 8.1%: a spread of 3.3% a year. Tobias looked at
who was in the top fifth: four in five are smaller than the median company, and technology companies are twice as
common there as in the bottom fifth. "That is not a founder signal," he said. "That is a list of small software
companies." This lesson turns a raw measure into a score that compares like with like on each date, and sorts the
universe on it.

## From raw measure to score

A **signal** is a number per company per date that is meant to rank expected returns. Building one has four steps,
each a decision the research plan should fix in advance:

1. **Universe.** Which companies are scored on each date: here, the family companies (a published stake above zero)
   in the point-in-time universe.
2. **Clean the raw measure.** Extreme values are often errors or special cases; **winsorising** (A3.7) clips them to a
   percentile.
3. **Make it comparable.** Within each date, and usually within each sector, put the values on a common scale: a
   **z-score** or a **rank**.
4. **Use only what was known.** Every input enters on the day it was published (C8.2).

## Cross-sectional, not time series

Each date is its own sample. A stake of 0.25 is high in utilities, where families rarely hold much, and ordinary in
technology. And next year the whole distribution may shift. So every statistic in a cross-sectional signal is computed
**across companies on one date**, never across dates:

```python
w = frame.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
```

Winsorising with percentiles computed over the **whole history** instead is a quiet form of look-ahead: the clip
applied in 2021 would depend on stakes published in 2026. Here it changes 1,270 of 47,199 company-months.

## Within sector: z-scores and ranks

The firm's founder score (c8_definitions.md section 3) is a within-sector z-score of the winsorised stake:

$$
z_{i,t} = \frac{x_{i,t} - \bar x_{s,t}}{s_{s,t}}
$$

with $x_{i,t}$ company $i$'s winsorised stake on date $t$, and $\bar x_{s,t}$, $s_{s,t}$ the mean and sample standard
deviation (`ddof=1`) of the stakes in its sector $s$ that date. A sector with fewer than five family companies on a
date gets no score: a z-score of two companies compares nothing.

```python
g = fam.groupby(["date", "sector"])["w"]
fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
```

The **rank** alternative is `groupby(["date", "sector"])["w"].rank(pct=True)`: each company's average rank over the
number of companies. In SQL, `CUME_DIST()` gives `rank(method="max", pct=True)`, and `PERCENT_RANK()` is something else
again, $(r - 1)/(n - 1)$ with tied rows sharing the lowest rank: three conventions that agree only without ties. Ranks
ignore how far apart values are: robust to outliers, but they throw away distance. Z-scores keep distance, and need
winsorising first.

| | z-score | rank |
|---|---|---|
| scale | standard deviations from the sector mean | 0 to 1 |
| outliers | dominate unless winsorised | cannot dominate |
| ties | equal scores | average ranks |
| what it keeps | distance between companies | order only |

**Within sector** removes one tilt: technology companies are 20% of the raw top fifth and 10% of the bottom; on the
score, 17% and 19%. It does **not** remove size: 80% of the score's top fifth are still smaller than the median company,
because within every sector small companies have larger family stakes. Removing that needs a regression, which C8.4
builds.

## Quantile portfolios

The plainest test of a signal is to sort on it. On each formation date:

1. split the scored companies into $n$ groups of equal size by the score (`pd.qcut` on `rank(method="first")`, so that
   ties are broken and every group has its share);
2. hold each group for the following month and record its mean `next_return`, **equal-weighted** (the signal's view)
   or weighted by market cap (an investor's view);
3. the **long-short spread** is the top group minus the bottom group, dated by the month in which it is earned.

The spread is self-financing, like C4.8's factors, so it needs no risk-free rate. It answers a different question from
a regression: not "how much return per unit of score" but "how different are the companies the signal likes from the
ones it dislikes", and it shows whether the relation is monotonic. On the raw stake the five quintiles earned 8.1%,
9.2%, 8.0%, 8.1% and 11.4% a year: everything happens in the top fifth. On the within-sector score the spread falls to
1.6% a year, with $t = 1.05$.

## A signal is a function of the date

A signal built correctly is a function: for each date, the score from the data published by that date. The firm
checks it the way it checked the join: compute the scores on the full history, cut every dated input (the panel by
date, the founder rows and filings by their publication date) at a probe date, compute again, and compare. A pooled
winsorisation, a z-score over all dates or a profit filter using a filing not yet published all move the value for a
probe date, and the auditor says so.

## The caveat

Every step above is a choice, and choices are variations. The plan of C8.1 counted them in advance: z-score or rank,
within sector or not, equal or value weights. Trying all of them and reporting the best is the forking path again.
And a spread that survives within sector has only survived one tilt: it is still mostly small companies, and in this
simulated market small and cheap companies revert upwards. That question belongs to C8.4.
