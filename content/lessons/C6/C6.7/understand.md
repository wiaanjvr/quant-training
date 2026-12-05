# Concentration and liquidity risk

The Beaumont family is thinking of bringing its wealth to the firm: USD 475.9 million, of which 6,500,000 shares of
Beaumont Hotels, the company the family founded, are worth USD 284.9 million, 59.9%. The rest is an index ETF, a bond ETF,
a gold ETC, four other shares and a private equity fund. The standard risk report treats Beaumont Hotels like any other
holding: a weight, a volatility, a 1-day VaR that assumes the whole book could be sold tomorrow at today's price.
Ingrid wants the two things that report hides: **how concentrated** the family is, and **how long it would take to get
out**, and what that does to the risk.

All figures are in US dollars, the family's base currency, on 30 October 2026, with risk estimated on every daily
return since 2023-11-02.

## Concentration

With $w_i$ each holding's share of the whole value, the **Herfindahl index** and the effective number of holdings
(C4.4) are

$$
\text{HHI} = \sum_i w_i^2, \qquad N_{\text{eff}} = \frac{1}{\text{HHI}}
$$

The family has nine holdings and an HHI of 0.403: $N_{\text{eff}} = 2.48$. The **top-$N$ share** is simpler still:
the largest holding is 59.9% and the top three 88.2%. The same measures work on groups, a sector, a currency, an issuer,
after adding the weights within each group (`groupby`, A3).

Funds need one more step: an index fund is a slice of its index. Beaumont Hotels is 1.27% of the firm's index, so the
family's USD 80 million in MWEI holds another 0.21 points of it: **look-through** exposure 60.1%. Here it barely
matters; for a family whose ETF tracks a narrow sector index it can double a stake.

## How long it takes to sell

C1.3 set the desk's rules, and the firm keeps them: **average daily volume** (ADV) is the mean volume over the last
20 business days, a sale may take at most 20% of it each day, and a partial day is a day:

$$
d_i = \left\lceil \frac{q_i}{0.2\,\text{ADV}_i} \right\rceil
$$

Beaumont Hotels traded 282,039 shares a day over those 20 days, so the family's stake takes **116 business days**,
more than five months. Arden Motors, a much smaller holding but a thin share, takes 18. An ETF or ETC is different:
authorised participants create and redeem units against the underlying basket (C1.7), so its liquidity is that of
the index, not of its own screen, and the firm takes it to sell in a day. The private fund cannot be sold at all
before its term (C1.9): its USD 15 million is **not liquidatable**, whatever the horizon.

The **liquidity profile** says how much of the family can be turned into cash, and by when, selling each holding in
equal daily slices:

| Within | 1 day | 5 days | 21 days | 63 days | 126 days |
|---|---|---|---|---|---|
| Share of the family sold | 34.1% | 38.8% | 47.8% | 69.5% | 96.8% |

## What a slow exit does to risk

The 1-day 99% parametric VaR of the liquid holdings (C6.3) is USD 13.06 million. It describes a family that could sell
everything at tomorrow's close. This one cannot. Sold in equal slices over $d_i$ days, holding $i$ is still exposed by
$x_{k,i} = V_i\,(d_i - k + 1)/d_i$ during day $k$, and every day of the sale carries its own risk. With independent
days the variances add:

$$
\text{LVaR}_c = z_c\sqrt{\sum_{k=1}^{\max d} \mathbf{x}_k^\top\boldsymbol\Sigma_d\,\mathbf{x}_k} \;+\; \sum_i c_i
$$

with $\boldsymbol\Sigma_d$ the daily covariance. For one holding it collapses to
$z_c\,\sigma V\sqrt{(d+1)(2d+1)/(6d)}$: Beaumont Hotels' 116 days multiply its 1-day figure by 6.26. The second term is
the **cost** of the sale, C1.3's again: half the quoted spread, plus the square-root impact of each day's slice,

$$
c_i = V_i\left(\tfrac12\,\bar s_i + \sigma_i\sqrt{\frac{q_i}{d_i\,\text{ADV}_i}}\right)
$$

with $\bar s_i$ the average quoted spread over the same 20 days and $\sigma_i$ the daily volatility. Our market data
carries volumes but not spreads; the dealing desk's quotes are in `spreads.csv`. Beaumont Hotels' spread averaged
4.96 bps, and its sale would cost about USD 2.27 million, almost all of it impact.

```python
d = np.ceil(quantity / (0.2 * volumes.iloc[-20:].mean()))
x = values * np.maximum(0.0, (d - k + 1) / d)        # exposure on day k of the sale
```

The family's liquidity-adjusted VaR is **USD 74.6 million**, 5.7 times the 1-day figure. Over months, the normal model
and independent days are rough (C6.3), so read the figure as how much the slow exit adds, not as a forecast of a loss.

## The single stock

Beaumont Hotels is 59.9% of the money and 86.9% of the 1-day risk. Its volatility is 27.4% a year, and only 45% of its
variance moves with the index: the rest is the company's own, which no amount of other holdings diversifies, and which
the market does not pay for (C4.7). Its worst fall in three years was 44.3%, against the index's 22.4%. A founder's
reasons for holding are rarely about risk, and the report should not pretend otherwise; it should make the size of
the bet visible.

## When markets seize up

Liquidity disappears exactly when it is wanted. In the firm's `liquidity_crisis` history, volumes fell by more than
half and spreads widened about fivefold. Over the 20 days to 29 January 2025, the middle of that crisis, Beaumont
Hotels traded 162,852 shares a day with a spread of 27.2 bps: the same stake would take **200 days** to sell, and every
one of them is a day of exposure to the share and of a falling price.
