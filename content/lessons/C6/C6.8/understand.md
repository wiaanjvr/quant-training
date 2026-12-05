# Currency, interest rate and credit risk

The Farrington family lives in London and spends in sterling. It holds GBP 3.91 million: sterling shares (35.8%),
dollar shares (35.6%), and two bonds issued by Strand Residential, a Johannesburg property company, in rand (28.6%),
bought for their 12% yields. Ingrid wants to show the family how much of its risk has nothing to do with the
companies it chose: the pound against the dollar and the rand, rand interest rates, and Strand Residential's ability to
pay. Each needs its own measure.

Figures use today's weights, 30 October 2026, held constant over the 586 days on which all fourteen holdings have a
return: the 2036 bond was issued in August 2024. Money is in sterling at today's rates.

## Currency: the risk the family did not pick

A foreign holding's sterling return compounds two returns (C1.6), the holding's in its own currency and the
currency's against the pound:

$$
r^B = (1 + r^L)(1 + r^X) - 1, \qquad r^X_t = \frac{S_t}{S_{t-1}} - 1
$$

with $S$ the sterling price of one dollar or one rand (`usd_per_unit` of the currency over that of GBP, C4.2). Unhedged,
the family's volatility is **13.22%**. To see how much of it the currencies carry, write the return as a sum of
exposures, $r_p \approx \sum_i w_i r^L_i + \sum_c e_c r^X_c$, with $e_c$ the weight held in currency $c$, and apply
lesson C6.6's decomposition to the holdings and the currencies together. The dropped cross term $r^L r^X$ changes the
volatility by less than a basis point.

| | Component | Share of risk |
|---|---|---|
| the fourteen holdings, in their own currencies | 10.91 points | 82.5% |
| the rand | 1.92 points | 14.5% |
| the dollar | 0.39 points | 2.9% |

The rand's own volatility against sterling was 13.7% a year, three times that of the bonds it carries. About a sixth
of the family's risk is currency, most of it from a decision to buy rand bonds for their yield.

## Hedging, and what it costs

A **hedge** sells the currency forward (C1.6). Rolled daily on the holding's value, the hedged return is the local
return plus the forward premium, the interest difference between the two currencies:

$$
r^H_t = r^L_t + \frac{y_{\text{GBP},t} - y_{c,t}}{252}
$$

with $y$ the 3M government yields of the same date (C4.6's convention). Hedging both currencies takes the volatility
to **11.91%**. It is not free: the rand's 3M yield is 6.69% against sterling's 3.25%, so every rand hedged costs about
3.4% a year, and the family's hedges together about 1.0% of its wealth. That is no fee: it is the part of the rand
bonds' yield that paid for carrying the rand.

Hedging can also remove a diversifier. For a sterling investor the dollar has tended to rise when shares fell, so
the unhedged dollar partly offsets the equity risk: the Master challenge measures what that does to the choice.

## Interest rates: duration in money

C1.5 showed that a bond's price falls when yields rise, by repricing. The rate of that fall at today's yield is the
**modified duration**, and its curvature the **convexity**:

$$
D = \frac{1}{P}\sum_k \frac{t_k\,\text{PV}_k}{1 + y/f}, \qquad C = \frac{1}{P}\sum_k \frac{t_k (t_k + 1/f)\,\text{PV}_k}{(1 + y/f)^2},
\qquad \frac{\Delta P}{P} \approx -D\,\Delta y + \tfrac12 C\,\Delta y^2
$$

with $P$ the dirty price, $\text{PV}_k$ the $k$-th cash flow discounted at the bond's yield $y$ (compounded $f$ times a
year), and $t_k$ its time in years. B2.3 derived them; here they are tools. The risk report wants money, so the firm
quotes **DV01**: what one basis point costs, positive for a long position:

$$
\text{DV01} = D \times \text{dirty value} \times 0.0001
$$

| Strand Residential | Yield | $D$ | $C$ | Value | DV01 |
|---|---|---|---|---|---|
| 11% 2031 | 12.10% | 3.42 | 15.4 | GBP 647,338 | GBP 221 |
| 12.625% 2036 | 12.87% | 5.33 | 41.8 | GBP 471,311 | GBP 251 |

A 100 bps rise in rand yields costs GBP 45,786, repriced; duration alone says 47,230 and duration with convexity
45,748. In sterling, the rand's move comes on top.

## Credit: spread, spread risk and expected loss

The **spread** is the bond's yield over the government's in the same currency (C1.5): here the rand par yield,
interpolated between quoted maturities. The 2031 bond pays 359 bps over, the 2036 bond 372. For a fixed coupon a move
in the spread is a move in the yield, so the **spread DV01** (CS01) is the same GBP 472. The difference is the cause:
government yields and spreads often move in opposite directions in a flight to safety, and in a rand sell-off they rise
together.

Default is the other credit risk. Over a year,

$$
\text{EL} = \text{PD} \times (\text{dirty value} - R \times \text{face})
$$

with $R = 0.40$ of face recovered (C1.5's 60% loss). The firm's credit committee puts a one-year default probability of
0.8% on a BB issuer (`rating_pd.csv`, a real-world assumption), so the family's expected loss is about **GBP 5,389 a
year**. Read the other way, a spread that paid only for expected loss would mean a default rate of $s/(1 - R)$: 6.2% a
year for the 2036 bond. Investors are paid far more than the expected loss: for the uncertainty, for losses that arrive
in the worst years, and for bonds that are hard to sell then.

## The caveat

Each measure is local. Duration describes small parallel moves; a rand crisis brings large ones, in the currency, the
yield curve and the spread at once. The currency figures rest on 586 days of correlations that can change, and the
expected loss on a rating table that is an assumption, not an observation.
