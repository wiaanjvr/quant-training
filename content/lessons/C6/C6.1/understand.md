# Volatility

The firm's equity sleeve is held in the Meridian World Equity Index ETF, which tracks the universe index
(`index.csv`), and Ingrid's weekly risk pack gives its volatility as the standard deviation of every daily return
since November 2023, annualised. On Friday 10 October 2025 the pack said 14.65%. On Monday the index rose 4.40%, the
first day of a high-volatility spell that ran for 44 business days at a realised volatility of 40.4%. Two weeks in,
on Friday 24 October, the pack said 15.39%. Nothing in the calculation was wrong. It answered a question nobody was
asking: what has volatility averaged over two very different years? Ingrid wants an estimate that says what
volatility is **now**.

Throughout, returns are daily simple returns in USD, $r_t = P_t / P_{t-1} - 1$, and volatility is annualised with
$\sqrt{252}$ (B4.1). The firm's definitions are in its C6 sheet; this lesson builds them.

## Window volatility: precision against relevance

The estimate dated $t$ from a window of $w$ returns is the sample standard deviation (`ddof=1`) of the $w$ returns
ending at $t$:

$$
\hat\sigma_t = \sqrt{252} \cdot \operatorname{std}(r_{t-w+1}, \dots, r_t)
$$

```python
vol_63 = returns.rolling(63).std() * np.sqrt(252)     # NaN until 63 returns exist (A3.5)
full = returns.expanding(2).std() * np.sqrt(252)      # every return so far
```

C4.3 gave the trade-off: the standard error of a volatility estimate is about $\hat\sigma/\sqrt{2(n-1)}$, so a long
window is precise and a short one is not. On the Friday, the 63-day figure was 10.59% with a standard error of
about 0.95 points; the full-history figure 14.65%, with 0.46. But the full history was precise about an average of a
2024 bear market and a calm summer, and it was **too high** on the Friday (the last quarter had run at about 10.6%)
and **too low** a fortnight later. A long window is wrong in both directions, and slow to notice either.

| Date | Full history | 252 days | 63 days | 21 days | EWMA, $\lambda = 0.94$ |
|---|---|---|---|---|---|
| Fri 10 Oct 2025 | 14.65% | 14.05% | 10.59% | 10.12% | 12.18% |
| Mon 13 Oct 2025 | 14.95% | 14.70% | 13.48% | 17.27% | 20.79% |
| Fri 24 Oct 2025 | 15.39% | 15.65% | 17.64% | 26.51% | 25.47% |
| Fri 30 Jan 2026 | 17.64% | 20.99% | 30.00% | 8.52% | 17.33% |

A short window reacts, but it has a second flaw, visible in the last row. Every day in the window counts equally
and then drops out all at once, so 21 business days after the spell ended the 21-day figure fell to 8.52%, as if the
storm had never happened. The estimate's shape is set by the calendar, not by the market.

Two smaller choices barely matter for daily data. Log returns give 16.60% over the whole record against 16.59% from
simple returns (C4.1), and weekly returns give 16.0% (C4.3's frequencies). The window is the choice that matters.

## Exponentially weighted volatility

The **EWMA** (exponentially weighted moving average) estimate gives every past day a weight, largest for yesterday
and shrinking geometrically. Its variance is updated once a day:

$$
\hat\sigma^2_t = \lambda\,\hat\sigma^2_{t-1} + (1 - \lambda)\,r_t^2
$$

where $\hat\sigma^2_t$ is the daily variance estimate known at the close of day $t$, $r_t$ that day's return, and
$\lambda$ the **decay factor**, 0.94 for daily data (the value RiskMetrics made standard). Unrolled, the weight on a
return $k$ days old is $(1 - \lambda)\lambda^k$: the eleven most recent days carry about half the weight, and the
**half-life** is $\ln 0.5 / \ln \lambda = 11.2$ days. Nothing ever drops out abruptly, so there is no ghost.

The firm's definition fixes three details that change the numbers:

- **No mean is subtracted**: it averages $r_t^2$, not squared deviations. Over a few weeks the daily mean is tiny
  against the daily volatility, and estimating it adds noise.
- **The seed** is the first squared return, $\hat\sigma^2_{t_1} = r_{t_1}^2$. Its weight after $k$ days is
  $\lambda^k$, 2.4% after 60, so reports start after a 60-day warm-up.
- **The estimate dated $t$ includes $r_t$**, and it is the forecast for day $t + 1$.

```python
var = returns.pow(2).ewm(alpha=1 - 0.94, adjust=False).mean()   # the recursion above, seeded with r_1^2
ewma_vol = np.sqrt(252 * var)
```

pandas' `ewm(...).std()` is a different estimator: it subtracts a weighted mean and corrects for bias, and gave
24.30% on 24 October against the firm's 25.47%. `adjust=True`, pandas' default, weights the first days
differently. Both are reasonable; neither is the firm's number.

EWMA's single overnight update took it from 12.18% to 20.79% on the first day of the spell. That is what Ingrid
asked for, with its price: one large day moves it a lot, in either direction.

## Why yesterday tells you about today: volatility clustering

A reacting estimate is only useful if today's volatility says something about tomorrow's. The
**autocorrelation** at lag $k$ is the correlation of a series with itself $k$ days earlier, `x.autocorr(k)` in
pandas. For the index's 782 returns:

| Lag | 1 | 2 | 3 |
|---|---|---|---|
| returns $r_t$ | 0.024 | $-0.041$ | $-0.015$ |
| squared returns $r_t^2$ | 0.404 | 0.268 | 0.256 |

For a series with no autocorrelation, estimates fall inside about $\pm 1.96/\sqrt{n} = \pm 0.070$ in 95% of samples.
The returns sit inside the band: yesterday's **direction** says nothing useful about today's. Their squares sit far
outside it: yesterday's **size** does. That is **volatility clustering**, large moves following large moves, and it
is why the days of a regime are not independent draws (B4.9, B4.10). It is also why the full-history figure is the
wrong forecast: if volatility clusters, the recent past is the relevant past.

## The caveat

EWMA reacts; it does not foresee. On the Friday before the spell it said 12.18%, lower than the full history, and
it could not have said anything else: no return before 13 October carried news of what came next. A volatility
estimate describes the market it has seen. It also forecasts as if today's level will persist, whereas volatility
tends to drift back towards its long-run level, so for horizons beyond a few weeks a long-run figure deserves a place
beside it. And $\lambda = 0.94$ is a judgement, not a law: 0.97 reacts more slowly (17.17% on the Monday) and jumps
less. Report the estimate with its method and the date it was known.
