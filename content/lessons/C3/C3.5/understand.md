# Terminal value

The draft that reached the investment committee values Blackwater Logistics (BKL) the way the broker's model does:
the same five-year forecast as yours, but with the years after FY2030 valued at 10.4 times FY2030's EBITDA, the
multiple BKL trades on today. In that draft, **82 per cent** of the enterprise value comes from the terminal value.
Eleanor's question is the right one: is that a valuation, or a guess about the distant future? A terminal value
cannot be avoided. It can be made a disciplined assumption instead of a hidden one.

## Two ways to value "everything after"

**Perpetuity growth.** From the end of the forecast, year $N$, free cash flow grows at $g_\infty$ for ever (C3.1):

$$
TV_N = \frac{\text{FCFF}_{N+1}}{r_{\text{WACC}} - g_\infty} = \frac{\text{FCFF}_N\,(1 + g_\infty)}{r_{\text{WACC}} - g_\infty}
$$

**Exit multiple.** The business is assumed to be worth, at year $N$, what similar businesses trade at today:

$$
TV_N = M \times \text{EBITDA}_N
$$

where $M$ is an EV/EBITDA multiple (C2.6). Either way $TV_N$ stands at the end of year $N$ and is discounted by $N$
years.

| BKL, WACC 14.4% | Perpetuity, $g_\infty$ = 5% | Exit multiple, 10.4 times |
|---|---|---|
| terminal value at FY2030 | 1,407.04 | 3,171.47 |
| present value | 718.09 | 1,618.57 |
| enterprise value | 1,082.29 | 1,982.77 |
| terminal share | 66% | 82% |

The same forecast, the same discount rate, and the value nearly doubles. Everything turns on what is assumed after
2030.

## Translate each method into the other's language

Every terminal value **implies** both a multiple and a perpetual growth rate, and each is a sanity check on the
other. The implied multiple is $TV_N / \text{EBITDA}_N$. The implied growth comes from solving the perpetuity
formula for $g$:

$$
g_{\text{implied}} = \frac{r_{\text{WACC}}\, TV_N - \text{FCFF}_N}{TV_N + \text{FCFF}_N}
$$

```python
tv_exit = 10.4 * 304.95                                   # 3,171.47
g_implied = (0.144 * tv_exit - 125.96) / (tv_exit + 125.96)   # 0.100: ten per cent a year, for ever
multiple_implied = 1407.04 / 304.95                       # 4.6 times EBITDA
```

At BKL's 14.4 per cent WACC, the exit multiple assumes its free cash flow grows at **10 per cent a year for ever**.
That is nearly twice the rand economy's long-run nominal growth: South African inflation has averaged about 4.6 per
cent since 2021 (3.7 per cent in the latest year) and real growth about 1 per cent, so the base case's 5 per cent is
a fair long-run nominal rate. A company that grows faster than its economy for ever eventually becomes the
economy. The exit multiple has quietly imported today's market price, and with it whatever growth and discount rate
the market is assuming, into a model whose purpose was to test that price. At about 9.5 per cent, the discount rate
the price implies (C3.4), the same multiple needs only about 5 per cent growth.

## Growth is not free

A business grows by investing. If new investment earns a return $\text{RONIC}$ (return on new invested capital),
growing at $g_\infty$ requires reinvesting a share $g_\infty / \text{RONIC}$ of NOPAT every year, and only the
rest is free cash flow:

$$
TV_N = \frac{\text{NOPAT}_{N+1}\,\left(1 - g_\infty / \text{RONIC}\right)}{r_{\text{WACC}} - g_\infty}
$$

This **value-driver** form exposes what the simple formula hides. BKL's last forecast year reinvests 38.36 of its
164.33 of NOPAT (capex less D&A, plus the rise in working capital), 23 per cent. Growing 5 per cent on that
reinvestment means each rand of new capital earns $0.05 / 0.233 = 21$ per cent, for ever. BKL's return on invested
capital (C2.4) in FY2025 was 12.1 per cent on the capital it started the year with (11.6 per cent on year-end
capital), below its WACC either way.

| Assumed RONIC | Meaning | Terminal value | EV |
|---|---|---|---|
| 21.4% | the simple formula, implicitly | 1,407 | 1,082 |
| 14.4%, the WACC | growth neither creates nor destroys value | 1,198 | 976 |
| 12.1%, FY2025 ROIC | growth destroys value | 1,077 | 914 |

When $\text{RONIC} = r_{\text{WACC}}$ the formula collapses to $\text{NOPAT}_{N+1} / r_{\text{WACC}}$: the growth
rate drops out, because growth that earns exactly its cost of capital adds nothing. Competition tends to push
returns on new investment towards the cost of capital in the long run, which makes this a common, conservative
terminal assumption.

## The sanity checks

| Check | BKL base case | Warning sign |
|---|---|---|
| $g_\infty$ against long-run nominal growth | 5%, rand inflation plus about 1% | above the economy's nominal growth |
| $g_\infty$ against the risk-free rate | 5% against 9.4% | at or above it |
| implied RONIC against ROIC and WACC | 21% against 12% and 14% | far above both |
| implied multiple against today's | 4.6 against 10.4 | a large gap either way needs explaining |
| terminal share | 66% | above about 75%: the forecast years decide little |

The final-year forecast must also be a **steady state**: margins stable, growth at the terminal rate, investment
consistent with that growth. A terminal value built on a year with an unusual margin or a capex holiday multiplies
the anomaly for ever.

## The honest answer to Eleanor

A terminal share of two thirds is normal for a company that will exist long after any forecast. It is not a reason
to distrust a DCF, but it is a reason to spend as much care on $g_\infty$, the final year and the return on new
capital as on the five forecast years together. The exit-multiple draft is not wrong because its share is 82 per
cent; it is wrong because, at the 14.4 per cent WACC the rest of the model uses, its terminal value assumes growth
that the rand economy cannot deliver. And no
choice among the methods makes the answer precise: each is a different assumption about the distant future, which is
why the next lessons present a valuation as a range.
