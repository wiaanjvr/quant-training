# Factor investing and the Fama-French models

Wrenfield Smaller Companies Fund has passed the test of lesson C4.7. Regressed on the market, it shows an alpha of
5.8% a year with a t-statistic of 2.9. Tobias has read its holdings: about four hundred companies a month, every one of
them small and cheap. In long histories of real markets, small and cheap companies have earned more than their betas
explain. If that is what Wrenfield earned, its alpha is the return to a style that a cheaper portfolio could have
delivered, and the CAPM is simply the wrong benchmark.

## Factor models

A **factor model** adds to the market other systematic sources of return, each represented by a portfolio:

$$
r_{p,t} - r_{f,t} = a + b\,\text{MKT}_t + s\,\text{SMB}_t + h\,\text{HML}_t + \varepsilon_t
$$

with $\text{MKT}$ the market's excess return and $\text{SMB}$, $\text{HML}$ the returns of two **long-short** portfolios.
Each loading says how much of that portfolio the fund behaves as if it held. The intercept $a$ is now what the fund
earned beyond a mix of the market, small-minus-big and cheap-minus-dear: alpha is always alpha *against something*.

## The Fama-French models

Fama and French's three-factor model (1993) added size and value to the market. Their five-factor model (2015) added
profitability and investment.

| Factor | Long | Short | In the firm's library |
|---|---|---|---|
| MKT | the market | cash | `MKT_RF` |
| SMB (size) | small companies | big companies | `SMB` |
| HML (value) | high book-to-market | low book-to-market | `HML` |
| RMW (profitability) | robust profitability | weak profitability | `QUAL` (C4.9) |
| CMA (investment) | conservative asset growth | aggressive asset growth | not built: the filings have no total assets |

So the firm's data supports four of the five-factor model's five factors. Say so whenever the model is quoted.

## Building a long-short factor: the 2x3 sort

At each month end $t$, for every company with a market cap:

1. **Size**: small if its market cap is at or below the median, big otherwise.
2. **Value**: low if its book-to-market is at or below the 30th percentile (pandas `quantile`), high if at or above
   the 70th, middle in between, among the companies that have both a market cap and a book-to-market.
3. Six portfolios, SL, SM, SH, BL, BM and BH, each **value-weighted** by market cap at $t$, held for the following
   month. A factor's return is dated by the month in which it is **earned**.

$$
\text{HML} = \tfrac12(SH + BH) - \tfrac12(SL + BL), \qquad
\text{SMB} = \tfrac13(SL + SM + SH) - \tfrac13(BL + BM + BH)
$$

Sorting on size first keeps HML from being a bet on small companies (most cheap companies are small), and averaging
over the three value groups keeps SMB from being a bet on value. Each factor is self-financing: the short leg pays for
the long one, so it needs no risk-free rate. One month's legs, value-weighted, look like this:

```python
d = month[month["bm"].notna()]
low, high = d["bm"].quantile([0.3, 0.7])
cheap = d[d["bm"] >= high]
value_leg = (cheap["next_return"] * cheap["mcap"]).sum() / cheap["mcap"].sum()
```

## What the firm knew, and when

A factor is a trading rule, so every input must be something the firm knew when it would have traded. The research
database (`screening.db`) records each filing's `published_on` date and keeps every restatement as a new row.

- **Point in time.** On a month end $t$, only filings with `published_on <= t` exist. A company's **latest known
  quarter** is the one with the latest `period_end` among them, in its version published last on or before $t$.
- **Restatements of old quarters do not replace new ones.** Radstock Gas filed its second quarter of 2024 on
  19 August and restated its first quarter on 8 October. On 31 October the latest known quarter is still the second;
  the most recently published filing is not.
- **Look-ahead.** Joining filings by `period_end` uses a quarter weeks before anyone could read it; using the final
  restated figures uses corrections that arrived months or years later.
- **Delistings.** A company that stops trading during a month earns its **delisting return**, its last close over
  the previous month end's, and the proceeds sit in cash. Dropping such companies is survivorship bias: the research
  vendor's file has none of the 142, and its average monthly return is 0.86% against 0.74% for all companies.
- **Currencies.** Market caps are in US dollars at each day's rate. Book equity is in the **reporting** currency,
  which differs from the listing currency for 66 companies, so it is converted at the reporting currency's rate.

## Size and value: evidence and decay

Both premia were documented in long histories of US share prices, and confirmed in many other markets. Since they
were published they have been weaker: the size premium has been hard to find in large, liquid companies, and value
went through a long stretch of underperformance in the 2010s. Whether they reward risk (cheap companies are often
fragile) or correct a mispricing (investors overpay for glamour) is still argued, and the answer matters: a mispricing
can be arbitraged away. In the firm's simulated universe, over 66 months to October 2026, HML averaged 6.9% a year
(t = 1.9) and SMB 2.2% (t = 1.1), each the mean over its simple standard error; with the Newey-West standard errors
C4.9 uses for a factor's mean, HML's t is 2.5, because its monthly returns are negatively autocorrelated.
These numbers describe this data and nothing else.

## Regressing a fund on the factors

The regression is B4.7's, with more columns, fitted all at once on the months where the fund and every factor have a
value. Monthly residuals can be autocorrelated, so the firm uses Newey-West standard errors with three lags (B4.8).
Because the residuals average zero, the fund's mean excess return splits exactly into alpha plus each loading times its
factor's mean: the **contribution** of each exposure.

Two cautions from B4. **Multicollinearity**: SMB and HML have a correlation of about $-0.24$ here, so their variance
inflation factor is only 1.06; the 2x3 sort is designed for that. **Multiple testing**: hundreds of factors have been
proposed in the academic literature, many found by sorting on everything until something passed. A new factor needs
a reason and a hurdle well above $t = 2$.

## The caveat

A factor-adjusted alpha of zero does not make a fund worthless: a family may want a small-cheap tilt. It changes the
question from "is the manager skilful?" to "what does the tilt cost here, and what would it cost elsewhere?" And a
premium measured on 66 months of one universe is an estimate with a wide interval, not a promise.
