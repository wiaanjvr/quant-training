# Bayesian statistics

The Kittiwake Global Opportunities Fund launched a year ago, and its first twelve months are spectacular: up 12.2%
while the firm's index fell 5.5%, ahead of it in eleven months of twelve, an annualised mean active return of 17.1%.
A t-test on the twelve months gives $p = 0.026$. Eleanor has watched hundreds of managers, and her view is that
most have little or no skill and that even the best add a few per cent a year. She wants her experience and
Kittiwake's year combined into one honest estimate. That is what Bayesian statistics does.

One convention runs through the lesson. Kittiwake's figures are **gross**: its returns before its 1.5% fee, as its
managers sent them. So its alpha is the value its managers add before charging for it, and the fund adds value after
its fee exactly when that alpha exceeds the fee. A record taken from NAVs is already net of the fee; to ask the same
question of it, add the fee back first, or compare its alpha with zero. Never do both: that charges the fee twice.

## Prior, likelihood, posterior

Bayes' theorem (B3.3) applies to unknown quantities as well as to events. Treat Kittiwake's true annual alpha,
$\mu_A$ (its true mean active return), as uncertain, and describe that uncertainty with a distribution:

- the **prior**, $p(\mu_A)$: what is believed before the data, here Eleanor's experience;
- the **likelihood**, $p(\text{data} \mid \mu_A)$: how probable the observed record is for each possible $\mu_A$;
- the **posterior**, $p(\mu_A \mid \text{data}) \propto p(\text{data} \mid \mu_A)\, p(\mu_A)$: the updated belief.

The posterior is a whole distribution, so it answers questions directly: the probability that $\mu_A$ exceeds the
fee, or the range that holds it with 95% probability.

## Normal prior, normal data

Eleanor's prior is $\mu_A \sim N(m_0, \tau^2)$ with $m_0 = 0$ and $\tau = 0.02$: true alphas centre on zero, and about
two in three lie within 2% a year of it. The data summarise as the sample's annualised mean $\hat\mu_A$, which (B4.3)
is approximately $N(\mu_A, s^2)$ with $s$ the tracking error over the square root of the years, treated here as
known. With a normal prior and a normal likelihood the posterior is normal too (the prior is **conjugate**), and
precisions, one over variances, add:

$$
\frac{1}{\tau_1^2} = \frac{1}{\tau^2} + \frac{1}{s^2}, \qquad
m_1 = \tau_1^2 \left( \frac{m_0}{\tau^2} + \frac{\hat\mu_A}{s^2} \right)
= B\, m_0 + (1 - B)\, \hat\mu_A, \quad B = \frac{s^2}{s^2 + \tau^2}
$$

The posterior mean is a weighted average of the prior mean and the data, and the weight $B$ on the prior is large
when the data are noisy. That pull towards the prior is **shrinkage**.

For Kittiwake, $\hat\mu_A = 0.171$ and $s = 0.0665$ (one year at a tracking error of 6.65%), so $B = 0.917$: the
posterior mean is $0.083 \times 0.171 = 0.0142$, a little over 1.4% a year, with $\tau_1 = 0.019$. The probability
that the true alpha beats Kittiwake's 1.5% fee is 0.48. Twelve months moved Eleanor's view, but not far, because
twelve months of a 6.65% tracking error say little.

## Beta prior, binomial data

Some questions are about proportions: in what share of months does Kittiwake beat its benchmark? With a **beta**
prior $\text{Beta}(c, d)$ on that probability and $k$ successes in $n$ months, the posterior is
$\text{Beta}(c + k, d + n - k)$: the prior acts like $c$ earlier successes and $d$ earlier failures. With
Eleanor's $\text{Beta}(10, 10)$, centred on a half, eleven months of twelve give $\text{Beta}(21, 11)$, with mean
$21 / 32 = 0.656$.

```python
from scipy import stats

stats.beta.ppf([0.025, 0.975], 21, 11)          # a 95% credible interval: about (0.49, 0.81)
stats.beta.sf(0.5, 21, 11)                      # P(probability above a half): 0.96
stats.norm.sf(0.015, loc=0.0142, scale=0.0192)  # P(alpha above the fee): 0.48
```

## Credible intervals

A 95% **credible interval** holds the parameter with 95% posterior probability; the equal-tailed one runs from the
2.5% to the 97.5% quantile of the posterior. For Kittiwake's alpha it is $m_1 \pm 1.96\, \tau_1$, about $-2.3\%$ to
$+5.2\%$. Compare the 95% confidence interval from the t-test, $2.5\%$ to $31.8\%$. They answer different
questions. The confidence interval (B4.3) is a statement about a procedure across repeated samples, and uses the
data alone. The credible interval is a probability statement about this fund's alpha, given the data and the prior.
Here it is far narrower and far lower, because Eleanor's prior says alphas of 20% almost never happen, and one year
cannot overturn that.

## Shrinkage across a watch list

Shrinkage matters most when comparing managers. Ranked by their raw records, the shortest and noisiest record tends
to come top, because noise is largest there. Ranked by posterior, every record is pulled towards the prior in
proportion to its noise, and a long, steady record can overtake a short, brilliant one. On Eleanor's watch list,
whose records are all gross (Halberd's NAV figure has its 1.4% fee added back), Kittiwake leads on its record but a
fund with eight years of 2.4% a year leads on the probability of beating its fee.

## The caveat

A posterior is only as good as its prior, and the prior is a choice. With $\tau = 0.01$ Kittiwake's posterior mean
is 0.4%; with $\tau = 0.04$ it is 4.6%. Say which prior was used and show how the answer moves with it. And the
model treats the tracking error as known and the months as independent and normal, which twelve months cannot
confirm.
