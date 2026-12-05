# Expected Shortfall and tail risk

The firm keeps alternative histories of its market for testing models (`v1/environments`), and Ingrid has replayed the
monthly VaR model through the one called `regime_change`: eighteen months of easy gains that end abruptly. The model
is the firm's standard, a 1-month 95% normal VaR with zero mean from the 250 daily returns before each month began.
When the market broke it said that losses beyond about 6.3% should happen one month in twenty. In the twelve months
from June 2025 to May 2026 they happened four times: $-15.1\%$, $-13.3\%$, $-11.0\%$ and $-14.3\%$. Nobody had asked how
bad those months would be, because VaR cannot answer that question. This lesson adds the measure that can, explains
why it is the better risk measure in principle, and turns "four times in twelve" into a test.

## Expected Shortfall

**Expected Shortfall** at confidence $c$ is the average loss in the worst $\alpha = 1 - c$ of outcomes: the expected loss
**given** that the VaR has been passed (a conditional expectation, B3.7):

$$
\text{ES}_c = \mathbb{E}\big[L \mid L \ge \text{VaR}_c\big]
$$

For a sample the C6 sheet fixes the rule: the average of the returns **at or below** the quantile that defines VaR,
so $\text{ES} \ge \text{VaR}$ always.

```python
q = np.quantile(returns, 1 - confidence)       # the VaR quantile (VaR = -q)
es = -returns[returns <= q].mean()             # the average of the tail, as a positive loss
```

For normal returns with zero mean there is a closed form, $\text{ES}_c = \sigma\,\varphi(z_c)/\alpha$, with $\varphi$ the standard
normal density: $2.063\sigma$ at 95% and $2.665\sigma$ at 99%, against VaRs of $1.645\sigma$ and $2.326\sigma$. For the
universe index's 782 daily returns:

| 1-day | VaR | ES | ES / VaR | Normal ES / VaR |
|---|---|---|---|---|
| 95% (the 40 worst days) | 1.68% | 2.41% | 1.43 | 1.25 |
| 99% (the 8 worst days) | 2.65% | 3.72% | 1.40 | 1.15 |

The history's tail is longer than the normal's beyond the VaR point (B3.4): fat tails make ES grow away from VaR.

## Coherence, and where VaR fails it

A risk measure $\rho$ is **coherent** if it is monotone (a position that always loses more is riskier), translation
invariant (adding cash reduces risk by that amount), positively homogeneous (doubling a position doubles its risk) and
**subadditive**: $\rho(A + B) \le \rho(A) + \rho(B)$, so that combining positions never creates risk. ES is coherent.
VaR is not subadditive, and the failure is easy to build.

Two structured notes, EUR 1 million each, each independently gains its 5% coupon with probability 0.96 and loses 60% with
probability 0.04. Alone, the 95% loss quantile is the coupon: **VaR is minus EUR 50,000**, a gain, because the bad outcome
is rarer than one in twenty. Together, at least one note fails with probability $1 - 0.96^2 = 0.0784$, more than 5%, so
the pair's 95% VaR is **EUR 550,000**. Two "riskless" positions make a risky one. ES sees the problem in each note:
EUR 470,000 alone, EUR 570,800 for the pair, less than the sum, as subadditivity requires. The practical lesson is
uncomfortable. A limit set in VaR can be met by splitting a book or by selling rare, large losses, and VaR rewards
exactly the positions that hide their risk beyond its threshold.

## Backtesting: counting exceedances

A VaR forecast for a period is built from data up to the period's start; the period is an **exceedance** when its
return falls below minus that VaR. If the model is right, each period exceeds with probability $p = \alpha$, independently,
so in $n$ periods the count $X$ is binomial (B3.4). The null hypothesis is "the model's rate is $p$" (B4.4).

For four exceedances in twelve months at $p = 0.05$, the exact one-sided p-value for "too many" is
$P(X \ge 4) = 0.0022$. **Kupiec's proportion-of-failures test** compares the likelihood of the count under $p$ with that
under the observed rate $\hat\pi = x/n$:

$$
\text{LR}_{\text{POF}} = -2\ln\!\big[(1-p)^{n-x}p^{x}\big] + 2\ln\!\big[(1-\hat\pi)^{n-x}\hat\pi^{x}\big] \sim \chi^2_1
$$

Here $\text{LR} = 9.51$ and $p = 0.0020$. With only twelve observations the $\chi^2$ approximation is rough, so the
exact binomial figure is the one to quote. Either way, four months in twelve is not bad luck at the stated 5%. And the
four months lost 13.4% on average where their forecasts had averaged 9.6%: the size of the miss is the part that hurts
clients.

## Exceedances that cluster

The count is not the whole test. Ingrid's daily backtest of the index, a 95% historical VaR from the previous 250
returns, has 30 exceedances in 532 days, 5.6%: Kupiec's $p = 0.51$, comfortably consistent with 5%. But 7 of them came
the day after another. **Christoffersen's independence test** compares the chance of an exceedance after an exceedance,
$\hat\pi_{11} = 7/30$, with the chance after a normal day, $\hat\pi_{01} = 23/501$; its statistic is 11.43, and
$p = 0.0007$. The model is right on average and wrong exactly when it matters: a 250-day window responds slowly, so in
a volatile spell it is passed day after day (C6.1's clustering). An EWMA-based normal VaR on the same days has 22
exceedances, only 2 of them consecutive, and passes both tests.

## The caveat

Passing a backtest says the model's failures were not detectably wrong in this sample, which is weak evidence: with a
few hundred days a test has little power, and a single history contains few crises. Failing on a replayed history is
evidence about the model, not a forecast. And ES, the better measure, is the harder one to backtest, because it is an
average over the very events that are rare. Report both, with their confidence, horizon and window, and with the
model's record of exceedances beside them.
