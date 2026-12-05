# Stress testing and scenario analysis

The Iyer Family Trust holds USD 8.10 million: 21 shares (60.6%, more than half of it by value in sterling), three dollar bonds (32.0%:
a Treasury, Northgate Brewing's 2037 and Castlegate Property's B-rated 2038) and the gold ETC (7.4%). After a bad
year the trustees asked two questions. What would another 2008 do to us? And what would it take to lose a third? A
VaR answers neither: it is a quantile of the past, under a model, at a stated confidence. A **stress test** asks what
a named event would do, and a **reverse stress test** asks which event would do a named amount of damage. Neither is a
forecast.

Money is in US dollars, the trust's base currency, with today's holdings (30 October 2026) and their values.

## Historical scenarios: replaying a crisis

The firm has no data for 2008. It has something more useful for testing: five synthetic histories of the same sixty
companies in markets that never happened (`v1/environments`). A **historical scenario** replays a window of one of
them on today's holdings. Each share moves by its own return over the window in its own currency,
$P_{\text{end}}/P_{\text{start}} - 1$; each currency by v1's rates over the same dates, since the environments are priced
with them; each bond by the scenario's yield change, repriced at its own yield plus that change (C6.8). The P&L is

$$
\text{P\&L} = \sum_i V_i\big((1 + m_i)(1 + x_i) - 1\big)
$$

with $m_i$ the holding's local move and $x_i$ its currency's. The firm's library uses each environment's deepest
index fall, peak to trough:

| Scenario | Window | Index | The trust |
|---|---|---|---|
| long bear | 2023-11-08 to 2026-02-10 | -67.7% | -41.6% |
| the turn ("another 2008") | 2025-05-15 to 2026-07-16 | -51.7% | -35.1% |
| rate shock | 2024-08-21 to 2025-01-08 | -36.1% | -29.3% |
| volatile slide | 2024-03-25 to 2024-09-25 | -39.8% | -24.3% |
| liquidity crisis | 2024-10-30 to 2024-12-23 | -21.0% | -11.2% |

Only `rate_shock` carries yields: over its window the 2-year Treasury yield rose 347 bps and the 10-year 194 bps, and
the trust's bonds lost USD 357,181 on top of the shares' 2.01 million. Shares and bonds fell together, the diversifier
failed (C4.3's correlation instability). In the other replays yields and spreads are held, and the result says so: a
replay is only as complete as its history. The turn, the nearest the library has to 2008, costs the trust 35%.

## Sensitivities

A **sensitivity** is the P&L for a unit move in one risk factor, the others held:

| Factor | Move | P&L |
|---|---|---|
| equity market | +1% | USD +39,875 |
| dollar interest rates | +1 bp | USD -1,777 (the DV01) |
| sterling against the dollar | +1% | USD +26,858 |
| gold | +1% | USD +5,998 |

The equity line is $\sum_i V_i\beta_i \times 0.01$, with each share's **beta** the OLS slope of its daily local return on
the index's (C4.7). The trust's equity exposure is 0.49 of its value. Sensitivities make any scenario a sum:
$\text{P\&L} \approx \mathbf{s}^\top\mathbf{x}$ for a vector of factor moves $\mathbf{x}$.

## Hypothetical scenarios

A **hypothetical scenario** is a set of moves someone designs: the investment committee's "crash" is equities down
35%, Treasury yields down 100 bps as money runs to safety, spreads up 250 bps for BBB and 600 for B, sterling down 15%
against the dollar and gold up 15%. Repricing every holding, the trust loses USD 1.68 million, 20.7%; the sensitivities
alone say 22.6%, because they ignore the bonds' convexity and the compounding of a share's fall with sterling's. A
hypothetical scenario can describe what history has not shown; its weakness is that someone must imagine it.

## Reverse stress: what would it take?

Turn the question round. Which combination of moves loses $L$, here a third of the trust, USD 2.70 million? Many do;
the useful one is the **most likely**. If the factor moves over a horizon of $h$ days are normal with covariance
$h\boldsymbol\Sigma$ ($\boldsymbol\Sigma$ the daily covariance of the four factors' moves), and the P&L is linear,
$\mathbf{s}^\top\mathbf{x} = -L$, the most likely move and its distance from no change, in standard deviations, are

$$
\mathbf{x}^* = -\frac{L\,h\boldsymbol\Sigma\mathbf{s}}{\mathbf{s}^\top h\boldsymbol\Sigma\mathbf{s}}, \qquad
k = \frac{L}{\sqrt{\mathbf{s}^\top h\boldsymbol\Sigma\mathbf{s}}}
$$

Over a quarter ($h = 63$) the answer is equities down 58%, Treasury yields down 74 bps, sterling down 20% and gold up
1.5%, at $k = 7.4$: a probability of order $10^{-14}$ under the normal model. Over a year $k = 3.7$. Estimated on the
163 stressed days alone, where correlations are higher, the quarter's $k$ falls to 4.9. Repricing the holdings at
$\mathbf{x}^*$ loses 2.44 million, not 2.70: convexity and compounding again, so the linear answer is a guide.

```python
x = -L * (S @ s) / (s @ S @ s)          # S = h x daily covariance of the factor moves
k = L / np.sqrt(s @ S @ s)
```

## The caveat

The normal model calls a third in a quarter impossible, and the library's long bear took 41.6% over 27 months. Both
statements are true, and together they are the lesson: a statistical model is calibrated on ordinary days, and crises
are not ordinary. Use the reverse stress to name the combination of events that would hurt, not to put a probability
on it. A stress test says what an event would cost; it never says the event will come.
