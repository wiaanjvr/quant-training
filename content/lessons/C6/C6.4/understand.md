# Monte Carlo VaR

The Kaltenbach Family Office reports in euros and holds EUR 18.31 million in 15 shares, euro and dollar listed.
Through another bank it also holds a structured note that the firm's risk system does not understand: a **barrier
reverse convertible** on Fenwick Medical (FNM), notional EUR 2.0 million, maturing on 30 November 2026, 21 business
days from now. The issuer values it at 103.50% of notional, EUR 2.07 million. Ingrid's system can only treat it as cash
or as EUR 2.07 million of FNM shares, and neither is what the note does. Its risk has to be simulated alongside
everything else.

## What the note pays

At maturity the note pays a 9% coupon, and returns the notional **unless** FNM closes below its **barrier**, 75% of its
initial fixing of 35.00 on 28 November 2025, that is 26.25. Below the barrier, the investor gets the share's performance
instead, $S_T / S_0$ times the notional, as if they had owned FNM all year. Per unit of notional:

$$
\text{payoff} = 0.09 + \begin{cases} 1 & \text{if } S_T \ge 0.75\,S_{\text{fix}} \\ S_T / S_{\text{fix}} & \text{otherwise} \end{cases}
$$

FNM closed at 28.62 on 30 October, 81.8% of the fixing, so a fall of 8.3% in the month breaches the barrier. At the
barrier the payoff drops from 1.09 to 0.84 at once: a **cliff**. A loss that is linear in nothing cannot be described
by a volatility and a $z$ value. Prices need not be modelled for this; the payoff at maturity is all the note is worth
at the horizon.

## The simulation

The firm's model (C6 sheet, section 8) treats the 21-day returns of the risk factors, here the 15 holdings and FNM, in
euros, as jointly normal with mean zero and covariance $h\hat{\boldsymbol\Sigma}_d$, the daily sample covariance of 782
returns times $h = 21$. B1.6 showed how to draw correlated returns: if the rows of $\mathbf{Z}$ are independent standard
normal draws and $\hat{\boldsymbol\Sigma}_d = \mathbf{L}\mathbf{L}^\top$ (Cholesky), the rows of $\mathbf{Z}\mathbf{L}^\top$ have
covariance $\hat{\boldsymbol\Sigma}_d$.

```python
L = np.linalg.cholesky(cov)                              # daily covariance, labelled as the values are
R = np.sqrt(h) * rng.standard_normal((n, len(cov))) @ L.T
shares_pnl = R @ values                                  # each scenario's gain or loss on the shares, EUR
ratio = spot_ratio * (1 + R[:, fnm])                     # FNM at maturity over its fixing
note_pnl = notional * (payoff(ratio) - price)
var_99 = -np.quantile(shares_pnl + note_pnl, 0.01)       # the C6 sheet's quantile rule, as for history
```

Each row is one possible month. The VaR is read from the simulated P&L exactly as historical VaR is read from the past,
which is why the same quantile rule serves both. Every draw comes from the function's own `rng` (A3, B3.8): a seed
reproduces a run, and checks can test it.

Two cross-checks keep the simulation honest. On the shares alone, a linear portfolio of normal returns, Monte Carlo
VaR must converge to the parametric figure of C6.3, $z_c\sigma_p\sqrt{h}$: EUR 2.29 million at 99%. And on the note
alone, the share of scenarios that breach must converge to the normal probability that FNM falls 8.3%: 17.4%.

## What the simulation shows

| 1-month VaR, EUR | Note alone, simulated | Note as FNM shares | Everything, simulated | Everything, note as shares |
|---|---|---|---|---|
| 95% | 492,000 | 301,000 | 1,775,000 | 1,746,000 |
| 99% | 591,000 | 426,000 | 2,550,000 | 2,470,000 |

With a 17% chance of a breach, the note's 95% loss already lies beyond the cliff, and the linear shortcut misses two
fifths of it. In the whole portfolio the note is a tenth of the value and the shares' own risk blurs the cliff, so the
error shrinks to EUR 80,000 at 99%. It is still an understatement, and it would be far larger for a family whose note
was a larger share of its wealth.

## How many scenarios?

A simulated VaR has Monte Carlo error (B3.8). For a quantile it is

$$
\operatorname{SE}(\widehat{\text{VaR}}) \approx \frac{\sqrt{\alpha(1 - \alpha)/n}}{f(q_\alpha)}
$$

where $f$ is the density of the P&L at the quantile: the thinner the tail, the larger the error. With 200,000 scenarios
the family's 99% VaR is uncertain by about EUR 9,500; about 180,000 scenarios buy a standard error of EUR 10,000, and
halving it costs four times as many. A way to estimate it without knowing $f$: the order statistics a standard error
either side of position $n\alpha$, $\hat q\big(\alpha \pm \sqrt{\alpha(1-\alpha)/n}\big)$, are about two standard errors
apart. Or run the simulation with several seeds and look at the spread.

## Choosing the distribution

The normal model has thin tails (C6.3), and its dependence is the same in calm and crisis. A **multivariate Student
$t$** with $\nu = 5$ degrees of freedom keeps the covariance but divides every asset's draw in a scenario by the same
random $\sqrt{W/\nu}$, $W \sim \chi^2_\nu$, scaled by $\sqrt{(\nu-2)/\nu}$ so the variance is unchanged. A small $W$
makes every asset move a lot at once: joint crashes. The family's 99% VaR rises to EUR 2.86 million, 12% more, while its
95% VaR falls to EUR 1.69 million, the fat-tail signature again.

## The caveat

A Monte Carlo VaR is precise about its model and silent about the model's errors. Its standard error of EUR 9,500 is
small beside the EUR 300,000 between the normal and $t$ answers, and beside the uncertainty in a covariance matrix
estimated from three years. The note also carries risks no return model sees: the issuer can default, and a note
cannot be sold before maturity except back to the bank that issued it, at its price.
