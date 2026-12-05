# Maximum drawdown

Camille Laurent has stopped quoting volatility to clients. "Nobody has ever rung me about a standard deviation," she
says. "They ring when they are down twenty per cent, and they ring again a year later because they are still down."
The Growth model portfolio fell 18.29% from its peak on 2 January 2024 to its trough on 14 January 2025, and did not
regain that peak until 26 September 2025: 453 business days under water, almost 21 months. Its volatility over the
same three years, 13.8% a year, says none of that. Camille wants, for every model portfolio, the worst fall and how
long it took to recover, and a way to tell a new client what to expect.

Throughout, $V_t$ is a portfolio's value at the close of business day $t$ (the files are the model portfolios'
values in USD, net of fund charges and gross of the firm's fee, rebalanced monthly as in C4.2).

## The drawdown series

A1.4 defined the drawdown from the running peak, and C4.6 fixed its sign:

$$
D_t = \frac{V_t}{\max_{s \le t} V_s} - 1 \le 0, \qquad \text{maximum drawdown} = \min_t D_t
$$

The running peak includes the first value, so a portfolio that falls on its first day is already in drawdown, and a
maximum drawdown is a **negative** decimal (0.0 for a series that never falls). The loop is the accumulator pattern
of A1.4: carry the peak, update it, compare. The vectorised form computes the running peak in one call (A3):

```python
drawdown = values / values.cummax() - 1               # pandas
drawdown = v / np.maximum.accumulate(v) - 1           # numpy
```

Dividing by `values.max()` instead is a classic error: it measures every day against a peak that may not have
happened yet, which is look-ahead in a single line.

A fall must be recovered by a larger rise. From a drawdown $D$, the gain needed to get back is
$1/(1 + D) - 1$: the Growth model needed 22.39% from its trough to regain an 18.29% fall.

## Episodes: peak, trough, recovery

A drawdown **episode** is a run of days under water. The C6 sheet fixes its dates:

- the **peak** is the last date before the run, where $D = 0$;
- the **trough** is the date of the run's lowest $D$;
- the **recovery** is the first date after the trough with $D = 0$ again, or none if the series ends under water.

Durations are counted in rows, which here are business days: **decline** = trough − peak, **recovery time** =
recovery − trough, **time under water** = recovery − peak. An episode with no recovery is **ongoing**: its time
under water so far is the last date − peak, a lower bound, and a report must say so rather than present it as
finished. Because `values / values.cummax() - 1` is exactly 0.0 on any new or equal peak, the dates need no
tolerance.

| Model | Deepest fall | Peak | Trough | Recovered | Business days under water |
|---|---|---|---|---|---|
| Cautious | $-5.63\%$ | 6 Mar 2024 | 8 Jan 2025 | 26 Mar 2025 | 275 |
| Balanced | $-11.09\%$ | 5 Jan 2024 | 8 Jan 2025 | 25 Apr 2025 | 340 |
| Growth | $-18.29\%$ | 2 Jan 2024 | 14 Jan 2025 | 26 Sep 2025 | 453 |
| Flagship | $-10.97\%$ | 5 Jan 2024 | 8 Jan 2025 | 25 Apr 2025 | 340 |
| Income | $-3.11\%$ | 11 May 2026 | 10 Aug 2026 | not yet | 124, ongoing |

Two lessons hide in that table. The Cautious model's fall was shallow, but it spent more than a year under water,
and for a client drawing an income that matters as much as the depth. **The deepest drawdown and the longest time
under water are different questions** and can belong to different episodes. And Income's record began on
2 February 2026: its "worst" fall is the worst of nine months, not a property of the portfolio. Growth, too, has been
under water since 5 November 2025, 6.42% below its peak at the end of October 2026: an ongoing episode.

Business days convert to years at about 261 a year in this calendar, not 252, so 453 business days is about 1.7
years; dividing by 252 would overstate it by 3.5%. The table reports business days and says so.

## What drawdowns should a portfolio expect?

One history is one path. Before telling a client "the worst it has done is 18%", ask what three years of a
portfolio like this would typically produce. Simulate it: daily simple returns, independent and normal, with the
portfolio's annual mean $\mu$ and volatility $\sigma$ (mean $\mu/252$ and standard deviation $\sigma/\sqrt{252}$ a
day), many paths of 756 business days, and the maximum drawdown and longest time under water of each.

With the Growth model's own figures, $\mu = 5.15\%$ and $\sigma = 13.79\%$ a year, the median three-year maximum drawdown is
$-19.9\%$, one path in ten falls further than $-31.6\%$, about half fall at least 20%, and the median longest time under
water is 367 business days. The observed $-18.29\%$ was, if anything, a little kinder than typical: 59% of simulated
paths fell at least that far.

Depth scales with volatility; time under water grows as the mean return shrinks relative to volatility, which is
the Sharpe ratio's territory (C4.6). A portfolio whose return barely clears its noise spends most of its life below a
previous peak.

## The caveat

Everything in that outlook rests on $\mu$, and $\mu$ is the input the data know least: three years pin Growth's mean
down only to about $\pm 7.8$ points a year (B4.3). With $\mu = 0$ the median drawdown is about $-24\%$; with 10%, about
$-17\%$. Independent normal days also ignore clustering, which strings bad days together and deepens falls; B4.9's
block bootstrap keeps those runs, and still cannot invent a crisis the history lacks. A simulated distribution of
drawdowns is a statement about a model, not a forecast, and a client should hear it as "falls of this size are normal
for a portfolio like this", never as "this is the most you can lose".
