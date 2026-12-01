# Valuation uncertainty

A broker's research note on Juniper Foods, a holding in several families' portfolios, ends with a fair value
of USD 147.32 a share against a price of 132.57. Its inputs are revenue growth of 8%, an EBITDA margin of 18%,
capital spending of 4.2% of revenue, terminal growth of 3% and a WACC of 6.358%. Eleanor's question is short:
how can a figure built on five guessed inputs be known to the cent? It cannot. This lesson is about what to
say instead.

## False precision

Put the note's inputs into research's model of Juniper and it does give 147.32. Now round the WACC to 6.36%,
a change no one could detect in any market data: the value moves by about ten cents. Move it by one percentage
point, about the error in any estimate of a cost of capital, and the value falls by a quarter (to about 110) or
rises by almost half (to about 216). The cents in
147.32 are not information. They are the arithmetic's echo of a WACC quoted to three decimals.

**False precision** is reporting more digits than the inputs justify. It misleads twice: it implies a
certainty nobody has, and it invites comparisons ("10% upside") that the uncertainty swamps.

## Monte Carlo valuation

Instead of one value for each input, state a distribution that says how wrong you could plausibly be, draw
many joint sets of inputs, and value each one. The result is a distribution of values. Tobias's view of
Juniper:

| Input | Distribution |
|---|---|
| Revenue growth | normal, mean 7%, standard deviation 2% |
| EBITDA margin | normal, mean 17.5%, standard deviation 1.2% |
| Capex, share of revenue | uniform between 3.5% and 5% |
| WACC | uniform between 6% and 8% |
| Terminal growth | uniform between 2% and 3.5% |

The bounds keep the WACC above terminal growth in every draw, so the terminal value always converges. A
vectorised model values all the draws at once:

```python
import numpy as np
from juniper_model import value_per_share

rng = np.random.default_rng(20261201)
n = 20_000
values = value_per_share(rng.normal(0.07, 0.02, n), rng.normal(0.175, 0.012, n),
                         rng.uniform(0.035, 0.05, n), rng.uniform(0.06, 0.08, n),
                         rng.uniform(0.02, 0.035, n))
print(np.percentile(values, [10, 50, 90]).round(1))
```

The randomness rules from A3.2 apply with force. A function that simulates takes an `rng` argument, a
`numpy.random.Generator`, and draws only from it, never from `np.random.normal` or `random`. The script makes
one generator from a seed. Then a colleague who reruns the analysis gets the same numbers to the last
digit, and a different seed shows how much of the result is sampling noise.

## Two kinds of error

The mean of $n$ simulated values $V_i$ estimates the mean of the distribution with a **standard error**

$$
\operatorname{SE}(\bar V) = \frac{\hat\sigma_V}{\sqrt{n}},
$$

where $\hat\sigma_V$ is the sample standard deviation of the values. With $\hat\sigma_V \approx 26$ and
$n = 20{,}000$ that is about 0.18. More draws shrink this **simulation error** as fast as you can afford. They do
nothing about the **model error**: the distributions are judgements, and a simulation of a wrong judgement is
precisely wrong. Run enough draws that the simulation error is negligible, then stop polishing.

## Inputs that move together

C3.8's scenarios moved drivers together because the world does. A simulation does the same with a
**correlation**. If faster growth tends to come with better margins (fixed costs spread over more revenue),
build the second standard normal from the first:

$$
z_m = \rho\, z_g + \sqrt{1 - \rho^2}\, z_\perp,
$$

where $z_g$ and $z_\perp$ are independent standard normals. Then $z_m$ is standard normal with correlation $\rho$
to $z_g$, and scaling each by its mean and standard deviation gives the two inputs:

```python
z_growth, z_other = rng.standard_normal((2, n))
z_margin = rho * z_growth + np.sqrt(1 - rho**2) * z_other
growth, margin = 0.07 + 0.02 * z_growth, 0.175 + 0.012 * z_margin
```

`rng.multivariate_normal` does the same from a covariance matrix.

Positive correlation widens the distribution of values, because good and bad assumptions arrive together;
treating the inputs as independent understates the risk.

## Margin of safety and the reverse DCF

Benjamin Graham's **margin of safety** is the discount between price and estimated value that you demand before
buying, as insurance against being wrong:

$$
\text{margin of safety} = 1 - \frac{P}{\tilde V},
$$

with $\tilde V$ the median simulated value. With a distribution you can say more: the share of simulated values
below the price, and where the price falls among them. For Juniper the median is about 105 and the price
132.57 sits above roughly four in five simulated values: the margin of safety is negative.

The **reverse DCF** turns the question round: holding the other inputs at a view, which value of one input
makes the model's value equal the price? A root-finder (`scipy.optimize.brentq`, A3.11) answers it. With
Tobias's central view of everything else, Juniper's price implies revenue growth of about 13% a year for five
years, against 7.4% a year over the last four. That is a claim a committee can test against the company's
history, which no fair value to the cent is.

## Reporting honestly

| Instead of | Say |
|---|---|
| Fair value 147.32 | Fair value about 75 to 145, central estimate about 105 |
| 11% upside | The price sits in the upper part of the range; there is no margin of safety |
| Three significant figures from five guesses | A range rounded outwards to a sensible step, with the inputs that drive it |

Round the bounds *outwards* (the low one down, the high one up) so that rounding never narrows the range.

## The caveat

A simulated distribution is not a forecast of the share price. It describes the values your model gives over
inputs you think plausible, and it inherits every belief you put into it, including the shape of each
distribution and the correlations you forgot. Its tails are the least reliable part, exactly where losses
live. Its honesty lies in making the beliefs explicit and the width visible, not in being right.
