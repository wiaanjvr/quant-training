# Kernel density estimation

Camille Laurent is seeing the trustees of the Okafor Family Trust on Thursday, and she wants one picture of how
their portfolio's daily returns are distributed. She drew a histogram of the 782 daily returns of their USD trust
account (today's ten holdings at today's weights, applied to each past day's simple returns, rebalanced daily,
gross of fees). With 10 bins the tallest bar sits at a gain of 0.34% a day; with 25 bins it sits at a small loss,
-0.07%. With 60 bins the picture has 11 separate peaks, and with 120 it has 31. Nothing about the trust changed:
only the bin width did. A picture whose story depends on an arbitrary setting is not one to put in front of
trustees. This lesson replaces the histogram with an estimate whose one setting can be chosen and defended.

## From histogram to kernel

A histogram counts the returns that fall in fixed bins, so it depends on where the bin edges happen to fall as
well as on their width. A **kernel density estimate** (KDE) places a small smooth bump on every observation and
adds them up. With returns $x_1, \dots, x_n$, a kernel $K$ (a density symmetric about zero) and a **bandwidth**
$h > 0$:

$$
\hat f_h(x) = \frac{1}{n h} \sum_{i=1}^{n} K\!\left(\frac{x - x_i}{h}\right)
$$

The house kernel is the standard normal density, $K(z) = \varphi(z) = e^{-z^2/2} / \sqrt{2\pi}$. Each bump is
then a normal density centred on one return with standard deviation $h$, and $\hat f_h$ is their average: a
mixture of $n$ normals. There are no edges, so nothing depends on where a bin starts.

```python
import numpy as np

def kde(data, points, h):
    z = (np.asarray(points)[:, None] - np.asarray(data)[None, :]) / h     # (points, observations)
    return np.exp(-0.5 * z**2).sum(axis=1) / (len(data) * h * np.sqrt(2 * np.pi))
```

Because every bump integrates to one, so does $\hat f_h$, whatever the bandwidth (lesson B2.4's numerical
integration confirms it to six decimals on a fine grid). The same mixture gives the cdf (B3.4) in closed form,
an average of normal cdfs:

$$
\hat F_h(x) = \frac{1}{n} \sum_{i=1}^{n} \Phi\!\left(\frac{x - x_i}{h}\right)
$$

and a quantile (B4.1) is the root of $\hat F_h(x) = q$, which `scipy.optimize.brentq` finds to any accuracy you
ask for. The mixture also says what a KDE's variance is: the variance of the data (on $n$) plus $h^2$, because
each draw from it is an observation plus an independent normal step of size $h$.

## The bandwidth is the whole question

The kernel matters little; the bandwidth matters enormously. On the Okafor returns:

| Bandwidth $h$ | Local peaks in $\hat f_h$ | What it shows |
|---|---|---|
| 0.00052 (a quarter of Silverman's) | 25 | the noise of one particular three years |
| 0.00208 (Silverman's rule) | 5 | one main peak, a few ripples in the tails |
| 0.00832 (four times Silverman's) | 1 | a smooth hill that hides how peaked and fat-tailed the data is |

This is the **bias-variance trade-off**. A small $h$ follows every observation: low bias, but high variance,
because another three years would put the bumps somewhere else. A large $h$ is stable but biased: it flattens the
peak and spreads the bulk outwards, towards a normal shape the data does not have. The best $h$ shrinks as the
sample grows, at the rate $n^{-1/5}$.

**Silverman's rule of thumb** is the firm's default:

$$
h = 0.9 \, \min\!\left(\hat\sigma, \frac{\widehat{\text{IQR}}}{1.34}\right) n^{-1/5}
$$

with $\hat\sigma$ the sample standard deviation (`ddof=1`) and $\widehat{\text{IQR}}$ the interquartile range
(`np.quantile`'s default interpolation). For a normal distribution IQR/1.34 equals $\sigma$; taking the smaller of
the two protects against a few extreme days inflating $\hat\sigma$. For the Okafor returns,
$\hat\sigma = 0.951\%$, IQR/1.34 $= 0.876\%$ and $h = 0.00208$, about a fifth of a percentage point.

Rules of thumb assume the data is roughly normal. A data-driven alternative is **leave-one-out likelihood
cross-validation**: for each candidate $h$, estimate the density at each $x_i$ from the other $n - 1$ returns,
and add up the logs:

$$
\text{CV}(h) = \sum_{i=1}^{n} \log \hat f_{h,-i}(x_i), \qquad
\hat f_{h,-i}(x_i) = \frac{1}{(n-1)h} \sum_{j \ne i} \varphi\!\left(\frac{x_i - x_j}{h}\right)
$$

and choose the $h$ that makes it largest. Leaving $x_i$ out is the point: with it in, the bump on $x_i$ itself
would reward ever smaller bandwidths without limit.

## Libraries, and a trap in their names

`scipy.stats.gaussian_kde` uses the same Gaussian mixture, but its `bw_method` is a *factor* that multiplies the
data's standard deviation, not the bandwidth itself. To reproduce a bandwidth $h$:

```python
from scipy import stats

k = stats.gaussian_kde(x, bw_method=h / np.std(x, ddof=1))
k(points)                          # the density
k.integrate_box_1d(-np.inf, -0.02) # P(X <= -0.02)
```

Its default, `"scott"`, gives $h = \hat\sigma\, n^{-1/5}$ (0.00251 here), and its `"silverman"` gives
$1.06\,\hat\sigma\, n^{-1/5}$, which is not the textbook rule above. Seaborn's `kdeplot` (A3) calls scipy with
Scott's factor and multiplies it by `bw_adjust`. Always state the bandwidth you used as a number.

## What the picture says, and what it cannot

| Okafor trust, one day | Data | KDE (Silverman) | Normal fit |
|---|---|---|---|
| P(loss worse than 2%) | 1.92% (15 days) | 2.29% | 1.63% |
| 1% quantile | -2.58% | -2.62% | -2.18% |

Inside the range of the data the KDE agrees closely with the raw counts and smooths them. The normal fit misses
the fat tails, as B3.4 found.

## The caveat

A KDE is a smoothed copy of the sample, and it knows nothing beyond it. Its tails are normal tails of width $h$
attached to the most extreme days, so they fall away extremely fast. The worst day in the sample was -4.21%. The
KDE gives a day worse than one and a half times that a probability of about $10^{-27}$; a Student t fitted to the
same returns gives about $7 \times 10^{-5}$, once in about 55 years of trading days. A KDE is the right picture of
what three years looked like, and the wrong tool for how bad things can get. That question needs a model of the
tail itself, which is the subject of lesson B5.8.
