# Free cash flow valuation: the DCF

The investment committee is considering Blackwater Logistics (BKL), a rand-listed freight and warehousing
company. Eleanor Vale does not want a multiple or a broker's target price. She wants BKL's value built up from the
cash its business will generate, with every assumption on the page where she can disagree with it. That is a
**discounted cash flow** (DCF) valuation, and this lesson builds one from BKL's statements.

## The cash that belongs to everyone

**Free cash flow to the firm** (FCFF) is the cash the operations generate after the investment they need, before
anything is paid to lenders or shareholders:

$$
\text{FCFF} = \text{EBIT}\,(1 - t) + \text{D\&A} - \text{capex} - \Delta\text{NWC}
$$

| Term | Meaning |
|---|---|
| $\text{EBIT}\,(1 - t)$ | operating profit after the tax it would pay with no debt: NOPAT |
| $\text{D\&A}$ | depreciation and amortisation, deducted in EBIT but not paid in cash |
| capex | cash spent on property, plant and equipment (and capitalised development) |
| $\Delta\text{NWC}$ | the increase in net working capital: receivables plus inventory less payables |

Because it is before interest, FCFF belongs to lenders and shareholders together, so it is discounted at
$r_{\text{WACC}}$ (C3.3) and gives the **enterprise value**. The tax shield on interest is in the WACC; FCFF uses
taxes as if there were no debt, so the shield is counted once.

From `v1/finance` statements the signs need care (C2.3): capital expenditure and capitalised development are
**negative** in the cash flow statement, and `change_in_working_capital_m` is **negative** when working capital
absorbed cash. So the outflows are added, signs and all:

```python
fcff = (inc.operating_profit_m * (1 - tax_rate) + inc.depreciation_amortisation_m + inc.impairment_m
        + cf.other_non_cash_m + cf.change_in_working_capital_m
        + cf.capital_expenditure_m + cf.capitalised_development_m)
```

Impairments and other non-cash items are added back for the same reason as depreciation. The tax rate is each
year's tax expense over pre-tax income, and zero in a loss year. Acquisitions are left out: they buy growth that the
forecast would then have to model separately.

A second route proves the first. Operating cash flow is after interest and after the tax interest saved, so adding
back after-tax interest gives the same number:
$\text{FCFF} = \text{CFO} + \text{interest}\,(1 - t) + \text{capex}$. For BKL the two routes agree to the last
decimal in every year: 42.85, 42.33, 86.54, 80.39 and 71.02 ZAR million for FY2021 to FY2025.

The dataset's own `free_cash_flow_m`, operating cash flow plus capex, is **not** FCFF. It is after interest, so it
mixes the two claims: for BKL in FY2025 it is 54.63 against an FCFF of 71.02. Discounting it at the WACC charges for
debt twice, once in the cash flow and again in the rate (the matching pitfall of C3.3).

## The cash that belongs to shareholders

**Free cash flow to equity** (FCFE) is what is left after lenders have been paid and new borrowing has come in:

$$
\text{FCFE} = \text{FCFF} - \text{interest}\,(1 - t) + \text{net borrowing}
$$

It is discounted at the cost of equity $r_E$ and gives equity value directly. BKL's FY2025 FCFE was ZAR 64.93
million, but it swung from 3.42 in FY2023 (when BKL repaid debt) to 96.20 in FY2024: borrowing decisions make FCFE
lumpy, which is one reason the firm prefers FCFF for operating companies. The two routes agree only if the FCFE
forecast assumes the same debt as the WACC's weights do.

## The explicit forecast

A forecast is a set of **drivers** applied to a base year (C2.9). Eleanor's base case for BKL starts from FY2025
(year 0) and forecasts FY2026 to FY2030 (years 1 to 5):

| Driver | Value | Evidence |
|---|---|---|
| revenue growth | 9%, 8%, 7%, 6%, 5% | 9.0% a year FY2021 to FY2025, fading to long-run growth |
| EBITDA margin | 17.5% | 15.4% rising to 17.7% |
| D&A | 4.67% of revenue | 4.67% in every year |
| capex | 6.3% of revenue | five-year average 6.28% |
| NWC | 12% of revenue | 11.97% in every year |
| tax | 26.5% | 26.49% in every year |

Each year: revenue grows; EBITDA is the margin times revenue; EBIT is EBITDA less D&A; NOPAT is EBIT after tax;
capex and D&A are shares of revenue; NWC is 12% of revenue, and its **change** from the year before (starting from
the FY2025 balance sheet's 148.76) is the cash it absorbs.

| Year | Revenue | EBIT | FCFF |
|---|---|---|---|
| FY2026 | 1,354.84 | 173.83 | 91.86 |
| FY2027 | 1,463.22 | 187.73 | 101.13 |
| FY2028 | 1,565.65 | 200.87 | 109.83 |
| FY2029 | 1,659.59 | 212.93 | 118.18 |
| FY2030 | 1,742.57 | 223.57 | 125.96 |

## Discounting, and the years after

At BKL's WACC, rounded to 14.4%, the FCFF of year $k$ is divided by $1.144^k$: the five years are worth ZAR 364.20
million today. The business does not stop in FY2030, so a **terminal value** stands at the end of year 5 for every
later year: a Gordon value (C3.1) on FY2031's cash flow, $\text{FCFF}_5 (1 + g_\infty) / (r_{\text{WACC}} - g_\infty)$
with $g_\infty = 5\%$, discounted by five years. It is 1,407.04 at the end of FY2030 and worth 718.09 today, so the
enterprise value is ZAR 1,082.29 million, two thirds of it terminal. Lesson C3.5 is about that two thirds.

The house convention treats FY2026's cash flow as a full year away, although on 30 October 2026, the date of the
rates and the share price, most of FY2026 has passed. Exact dates would raise the value by roughly an eighth; the
convention keeps the method clear, and a professional model would add the stub period.

## Testing a valuation

A DCF is a chain of small calculations, and a slip anywhere moves the answer without any error appearing. Test the
pieces against facts that must hold (A3.8): one cash flow of 110 in year 1 at 10% is worth 100; a constant cash flow
growing at $g$ forecast for many years approaches the Gordon value; a higher WACC never raises the value; NWC that
does not change absorbs no cash.

Finally, the caveat Eleanor will raise. BKL's shares trade at an enterprise value of about ZAR 2,276 million,
twice this model's figure. That does not make the shares overvalued. It means the price and these assumptions
disagree: at these cash flows the price implies a discount rate of about 9.5 per cent, or growth far above the
forecast. A DCF is a disciplined statement of assumptions, and its precision says nothing about its accuracy.
