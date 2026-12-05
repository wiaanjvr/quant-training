# Option Greeks

Isobel Penrose signed her collar on 10 August 2026: 1,500,000 Halcyon shares, the two-year 32 puts bought and the 50
calls sold, no premium. By 30 October Halcyon had risen 21.2%, from 38.07 to 46.14, and her shares were worth EUR
12,105,000 more. Her statement, with the collar marked at the firm's values (C7.7: Black-Scholes, historical
volatility, the EUR curve), shows the whole position up only EUR 3,700,543, or 6.7%. She asks where the rest went. The
answer is a set of partial derivatives.

## The Greeks

An option's value is a function of several inputs, $V(S, \sigma, r, t)$. Its **Greeks** are its partial derivatives
(B2.5): how much it moves when one input moves and the others are held still.

| Greek | Definition | Call (no income) | Units here |
|---|---|---|---|
| delta $\delta$ | $\partial V / \partial S$ | $N(d_1)$; a put's is $N(d_1) - 1$ | per unit of spot |
| gamma $\Gamma$ | $\partial^2 V / \partial S^2$ | $\varphi(d_1) / (S \sigma \sqrt{T})$, the same for a put | per unit of spot, squared |
| vega $\nu$ | $\partial V / \partial \sigma$ | $S \varphi(d_1) \sqrt{T}$, the same for a put | per 1.00 of volatility |
| theta $\theta$ | $\partial V / \partial t$, time passing | $-\dfrac{S \varphi(d_1) \sigma}{2\sqrt{T}} - r K e^{-rT} N(d_2)$ | per year |
| rho $\rho$ | $\partial V / \partial r$ | $K T e^{-rT} N(d_2)$ | per 1.00 of rate |

Here $\varphi$ is the standard normal density. With income $q$, delta and gamma carry a factor $e^{-qT}$ and theta gains
a term. A put's theta is $-\frac{S\varphi(d_1)\sigma}{2\sqrt T} + rKe^{-rT}N(-d_2)$ and its rho $-KTe^{-rT}N(-d_2)$.
Desks quote vega per volatility point (divide by 100) and theta per day (divide by 365); the firm stores the
derivatives themselves and converts only for display, so that no number is ever divided twice.

Greeks add across a position, like DV01s (C7.2). Per share, Isobel's position is one share, one long put and one short
call, so its delta is $1 + \delta_{\text{put}} - \delta_{\text{call}}$. On 10 August that was $1 - 0.2515 - 0.5083 =
0.2402$: for every euro Halcyon rose, her position rose about 24 cents. Nothing was lost. The collar did what it
was built to do: she sold most of her exposure to the share, the downside to the bank through the put and the upside
through the call.

## Gamma, vega, theta and rho of a collar

| Per share, 10 August | Long 32 put | Short 50 call | Position, with the share |
|---|---|---|---|
| delta | -0.2515 | -0.5083 | 0.2402 |
| gamma | 0.0122 | -0.0152 | -0.0031 |
| vega | 17.18 | -21.49 | -4.31 |
| theta, per year | -1.70 | 2.91 | 1.21 |
| rho | -30.91 | -24.03 | -54.94 |

The call she sold is nearer the money than the put she bought, so it dominates: her position is short gamma (as the
share rises, the short call's delta grows and her own delta shrinks), short vega (a calmer Halcyon helps her), and long
theta (time passing earns her about EUR 5,000 a day on 1.5 million shares).

## The Taylor expansion of a profit

B2.3's Taylor expansion, in several variables at once (B2.5's gradient), splits a change in value into its causes:

$$
\Delta V \approx \delta\,\Delta S + \tfrac{1}{2}\Gamma\,(\Delta S)^2 + \nu\,\Delta\sigma + \theta\,\Delta t + \rho\,\Delta r
$$

From 10 August to 30 October, with the Greeks of 10 August, per share times 1.5 million:

| Term | Move | EUR |
|---|---|---|
| delta | spot +8.07 | +2,907,140 |
| gamma | | -149,295 |
| vega | volatility 48.60% to 45.49% | +201,318 |
| theta | 81 days | +403,719 |
| rho | rate +0.025 points | -20,813 |
| residual | higher-order and cross terms | +358,473 |
| actual | | +3,700,543 |

The first-order terms explain most of it; the residual is what a quadratic cannot capture over a 21% move, ten per cent
of the total. Like duration, the Greeks are local.

## Greeks by finite differences

Any pricing function, even one without a formula, has Greeks by B2.2's central differences:

$$
\delta \approx \frac{V(S + h) - V(S - h)}{2h}, \qquad \Gamma \approx \frac{V(S + h) - 2V(S) + V(S - h)}{h^2}
$$

The step matters. For the 50 call on 30 October, with $h$ a fraction of the spot:

| $h / S$ | delta, relative error | gamma, relative error |
|---|---|---|
| $10^{-2}$ | $2.5 \times 10^{-5}$ | $5.5 \times 10^{-6}$ |
| $10^{-4}$ | $2.5 \times 10^{-9}$ | $3.2 \times 10^{-8}$ |
| $10^{-6}$ | $1.0 \times 10^{-10}$ | $2.6 \times 10^{-4}$ |
| $10^{-7}$ | $3.5 \times 10^{-10}$ | $9.8 \times 10^{-3}$ |

Truncation shrinks with $h$; rounding grows like $\varepsilon V / h$ for delta and $\varepsilon V / h^2$ for gamma,
which is why gamma's best step is much larger. Bumping by a fraction of the spot keeps the step sensible for a share at
46 and an index at 1,140 alike. For a simulated price, both bumped prices must use the same random draws (**common
random numbers**); otherwise the difference is mostly noise divided by $2h$.

## The caveat

A Greek is a sensitivity within the model: the Black-Scholes delta at one volatility. If volatility rises when the share
falls, as it usually does, the true sensitivity differs. And a delta describes what happens, not what will happen: a
position with a delta of 0.24 gains less in a rally and loses less in a fall, which was the point of buying it.
