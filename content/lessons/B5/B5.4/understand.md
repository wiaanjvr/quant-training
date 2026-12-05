# Bayesian inference

The manager review (B4.B1) left Eleanor with twenty alphas, net of fees, and twenty standard errors. Read one at a
time they are wild: Shearwater Global Growth earned 6.9% a year over four years, Wigeon Frontier Markets 4.6%, Nightjar
Asia Growth -3.6%, each with a standard error of 3 to 5%. In B4.11 she shrank a record towards a prior she chose,
$N(0, 0.02^2)$. Her question now: can the twenty records themselves say how much to shrink? They can, and the tools for
checking the answer are the posterior predictive distribution and a deliberate look at the prior.

## Predicting the next observation

A posterior says what is believed about a parameter. A client asks about outcomes. The **posterior predictive
distribution** of a new observation $\tilde x$ averages its distribution over the posterior:

$$
p(\tilde x \mid \text{data}) = \int p(\tilde x \mid \theta)\, p(\theta \mid \text{data})\, d\theta
$$

With conjugate models it has a closed form. If the posterior is $\theta \sim N(m_1, \tau_1^2)$ and a new observation is
$N(\theta, \sigma^2)$, the predictive is $N(m_1, \tau_1^2 + \sigma^2)$: uncertainty about the parameter plus the noise
of the outcome. For Kittiwake (B4.11), the posterior for its annual alpha is $N(0.0142, 0.0192^2)$, and one year's
active return adds a tracking error of 0.0665: the predictive standard deviation is 0.0692, and the 90% predictive
interval runs from -10.0% to +12.8%. For counts, a $\text{Beta}(c, d)$ posterior and $n$ new trials give the
**beta-binomial** (`stats.betabinom(n, c, d)`): after eleven hits in twelve months and Eleanor's $\text{Beta}(10, 10)$
prior, the chance of nine or more hits next year is 0.39.

## Posterior predictive checks

A model can fit its own summary and still miss something obvious. A **posterior predictive check** simulates replicated
data sets from the posterior predictive and asks whether the observed data look like them, through a statistic $T$
chosen to probe a feature the model might get wrong:

$$
p_{\text{ppc}} = P\big(T(y^{\text{rep}}) \ge T(y) \mid y\big)
$$

Draw $\theta$ from the posterior, then a whole replicated record given $\theta$, compute $T$, and repeat. For Kittiwake,
take $T$ = the number of months it beat its benchmark. Under the posterior, the monthly active return has a mean of
$\theta/12$ and a standard deviation of $0.0665/\sqrt{12}$, and replicated years reach eleven hits only 0.6% of the
time. The check has found a conflict: Eleanor's sceptical prior pulls the alpha to 1.4% a year, and at that level
eleven winning months out of twelve is a rarity. Either the prior is too sceptical for this manager or the year was a
fluke. A small $p_{\text{ppc}}$ is not a verdict; it says which assumption to look at.

## Hierarchical models and partial pooling

Write $\hat a_j$ for manager $j$'s estimated alpha and $s_j$ for its standard error, and treat the true alphas as
drawn from a population:

$$
\hat a_j \sim N(a_j, s_j^2), \qquad a_j \sim N(\mu, \tau^2)
$$

Three answers are possible. **No pooling** ($\tau = \infty$) takes each record at face value. **Complete pooling**
($\tau = 0$) gives every manager the same alpha. **Partial pooling** estimates $\tau$ from how spread out the records
are, beyond what their standard errors explain. Integrating out $a_j$, each record is $\hat a_j \sim N(\mu, s_j^2 + \tau^2)$,
and maximising that **marginal likelihood** over $\mu$ and $\tau \ge 0$ (B5.1) is **empirical Bayes**. For the twenty,
$\hat\mu = 0.0066$ and $\hat\tau = 0.0113$. Each manager's posterior is then the conjugate update of B4.11, with the
group as the prior:

$$
\mathbb{E}[a_j \mid \text{data}] = B_j\,\hat\mu + (1 - B_j)\,\hat a_j, \qquad B_j = \frac{s_j^2}{s_j^2 + \hat\tau^2}
$$

Shearwater's four noisy years get $B_j = 0.87$ and fall from 6.9% to 1.5%. Greenshank's twenty precise years get 0.27
and keep 3.1% of their 4.0%. The ranking changes: Greenshank leads on the pooled estimates. Every estimate borrows
strength from the others, most for the shortest records.

## How much does the prior on tau matter?

Empirical Bayes treats $\hat\tau$ as known, yet twenty records barely pin it down: the marginal log-likelihood changes
by less than 2 between $\tau = 0.005$ and $\tau = 0.02$. **Full Bayes** puts a prior on $\tau$ too, and with a flat
prior on $\mu$ the posterior of $\tau$ alone is

$$
p(\tau \mid \text{data}) \propto p(\tau)\, V_\tau^{1/2} \prod_j (s_j^2 + \tau^2)^{-1/2}
\exp\!\left(-\frac{(\hat a_j - \hat\mu_\tau)^2}{2(s_j^2 + \tau^2)}\right)
$$

with $\hat\mu_\tau$ the precision-weighted mean of the $\hat a_j$ at that $\tau$ and $V_\tau = 1/\sum_j (s_j^2 + \tau^2)^{-1}$
its variance. One parameter, so evaluate it on a fine grid, normalise, and average each manager's conditional posterior
over the grid. The prior must be proper: a flat prior on $\log\tau$ gives a posterior that cannot be normalised,
because the likelihood stays positive as $\tau \to 0$. A half-normal prior on $\tau$ is a common choice.

**Prior sensitivity analysis** repeats the analysis under priors a reasonable sceptic or enthusiast might hold. With
half-normal scales of 0.005, 0.02 and 0.05, Shearwater's posterior mean is 1.3%, 1.7% and 1.8%, Greenshank's 2.6%,
3.1% and 3.2%, and Greenshank leads every time. A conclusion that survives that range can be stated; one that does not
must be reported with the prior attached.

## The caveat

Partial pooling assumes the managers are **exchangeable**: before seeing the records, nothing distinguishes one
manager's likely skill from another's. Twenty funds with different benchmarks and fees only roughly fit that. A normal
population also makes large alphas rare, and so shrinks a genuinely skilled manager as hard as a lucky one. And the buy
list is itself a selection of good-looking records, so its population is not every manager's.
