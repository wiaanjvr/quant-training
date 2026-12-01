# Outliers: error or event?

Two numbers reached the Brandt Family Trust's November report in the same week. Quillon Networks closed at
104.50 on Tuesday, and someone keyed it as 10,450: a decimal point lost, a price 100 times too large, and a
one-day return of +9,900%. On Thursday Crestfall Aerospace issued a profit warning and fell 38%. Both are
outliers. One is the firm's mistake and the other is the family's loss. Dev's fix deleted every move larger
than 20%, which removed both. This lesson is about telling them apart before deciding what to do.

## Flagging: four yardsticks

A **flag** says "a person should look at this". It is not yet a verdict.

**An absolute threshold** flags any return beyond a fixed size, such as 25% either way. It needs no
statistics and nothing can distort it. It also ignores the share itself: an 8% day is routine for a mining
company and extraordinary for a utility.

**A z-score** measures a return in standard deviations from the mean:

$$z_t = \frac{r_t - \bar r}{s}$$

where $r_t$ is the day's return, $\bar r$ the mean return and $s$ the standard deviation. It fails at the
moment you need it, because the outlier is part of its own yardstick. In the vendor feed, Sable
Therapeutics' 67.79 was keyed as 677.90. That one return, +9.34, raises SBT's standard deviation from about
1.6% a day to 60%. The next day's fall of 90%, out of the bad price, then scores $z = -1.56$ and is not
flagged at all. This is **masking**. In a small window it is worse: with $n$ returns no z-score can exceed
$(n-1)/\sqrt{n}$, so in a 10-day window a rule of $|z| > 3$ can never fire, however wrong a price is.

**A robust score** replaces the mean with the **median** and the standard deviation with the **median
absolute deviation** (MAD), neither of which one bad price can move far:

$$
\text{MAD} = \operatorname{median}\left(\lvert r_t - \operatorname{median}(r)\rvert\right) \qquad
\text{score}_t = \frac{r_t - \operatorname{median}(r)}{1.4826 \times \text{MAD}}
$$

For normally distributed data $1.4826 \times \text{MAD}$ estimates the standard deviation, so the score reads
like a z-score. The **interquartile range** does the same job: $\text{IQR} = Q_3 - Q_1$, the width of the
middle half, and $\text{IQR} / 1.349$ estimates the standard deviation. Tukey's fences flag anything below
$Q_1 - k \cdot \text{IQR}$ or above $Q_3 + k \cdot \text{IQR}$.

```python
centre = returns.median()
mad = (returns - centre).abs().median()
robust = (returns - centre) / (1.4826 * mad)   # SBT's fall out of the bad price: -61
```

**Context** asks whether a move is extreme *for this share, now*. Measure each day against the days before
it, and keep the day itself out of its own yardstick:

```python
previous = returns.shift(1).rolling(20, min_periods=15)
centre = previous.median()
spread = (previous.quantile(0.75) - previous.quantile(0.25)) / 1.349
context = (returns - centre) / spread
```

Amberley Mining fell 10.7% on 2 September. Against its whole year that is unremarkable, because last
December was stormy. Against a quiet August it is extraordinary.

| Rule | Strength | Weakness |
|---|---|---|
| absolute threshold | simple, cannot be distorted | blind to how volatile the share is |
| z-score | familiar | the outlier inflates its own yardstick |
| median and MAD, or IQR | one bad price barely moves it | needs enough ordinary days |
| rolling context | judges a move by its own period | no score until the window has filled |

## Error or event?

A flag needs evidence before it becomes a verdict.

- **Does the next close take it back?** A keyed price is one bad print. On Wednesday Quillon closed at
  103.95, within 1% of Monday's close. Crestfall closed at 6.21 on Friday, 40% below its close before the
  warning. A real move stays.
- **Is it a clean power of ten?** 10,450 against 104.50 is a factor of 100, a decimal point in the wrong
  place. The keying errors in the vendor's feed for the past year are factors of 10.
- **Is there a corporate action?** Northgate Brewing split 2-for-1 on 18 May: each share became two, and the
  price halved. A holder of 1,000 shares at 437.14 now holds 2,000 at 218.20. The feed shows -50% and the
  family lost 0.17%. The history is put right by dividing every earlier close by 2.
- **Did anything trade?** A profit warning trades ten times the usual volume.

Not every error is an outlier. Highveld Utilities closed at exactly 337.07 six days running while its
shares changed hands every day. A **stale** price is too *calm*, and no rule that looks for extremes can see
it. Count identical closes in a row instead.

When the evidence is not there yet, for example because the bad-looking price is the last row of the file,
the move stays as it is and is reported. Never repair what you cannot show to be wrong.

## Winsorising

**Winsorising** keeps every observation but pulls the extremes in to chosen quantiles:

```python
low, high = returns.quantile(0.01), returns.quantile(0.99)
clipped = returns.clip(lower=low, upper=high)   # missing values stay missing
```

It is acceptable when you estimate something *typical* from many observations that nobody can inspect one by
one: comparing the volatility of sixty shares for a research screen, say, while some feed errors may remain.
Say that you did it. It is not acceptable for any figure that reports what happened: a client's return, a
loss, a measure of tail risk. Winsorise Crestfall's November returns at the 5th and 95th percentiles and the
38% fall becomes a fall of 7%. The Brandts lost 514,800 GBP on 130,000 shares that day.

## Robust summaries

The mean has no defence against one bad value. The **median** ignores how extreme the extremes are. The
**trimmed mean** sorts the values, discards the $k = \lfloor p \times n \rfloor$ smallest and $k$ largest,
and averages the rest:

```python
values = np.sort(returns.dropna().to_numpy())
k = int(0.05 * len(values))
trimmed = values[k:len(values) - k].mean()     # not values[k:-k]: with k = 0 that is empty
```

For SBT over the year the mean daily return is +3.4%, the median -0.08% and the 5% trimmed mean -0.09%. One
keystroke is worth 3.4% a day to the mean.

A professional would add this. An outlier rule finds *unusual* numbers, not *wrong* ones. A price keyed 3%
too high passes every rule here, and a genuine crash fails all of them. The verdict comes from evidence
outside the number: the next day's price, the corporate actions calendar, the news.
